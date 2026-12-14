# DATA422 Team 1 (Pullman 1): Flight Delays, Cancellations & Weather Sensitivity

**Research Question:** How does weather sensitivity to flight delays and cancellations vary between a large hub airport (SEA) and smaller regional airports (GEG, PSC, BLI) in Washington State?

**Team Members:** Isaac-Jacob Sanchez, Megan Macaulay, Omar Ibrahim, Zander Edmond

## Data Sources & Verified Checks

| Table / File | Source | Observed Scope & Size | Key Notes |
|---|---|---|---|
| **Flights** (`flights_2026_all.csv`) | BTS Reporting Carrier On-Time Performance | 213,466 rows, 20 cols (Jan 1 – Jul 31, 2026; 111,028 WA-origin rows) | Check whether study window is trimmed to Jan 1 – Jul 9 or kept through Jul 31; delay-cause columns apply to 15+ min delays. |
| **Weather** (`weather_lcdv2_2026.csv`) | NOAA NCEI Local Climatological Data v2 | 95,309 rows, 62 cols, 7 stations (Jan 1 – Sep 30, 2026) | Mixes report types (`FM-15`, `SODHP`, `FM-16`, `FM-12`, `SOD`, `SOM`, `FM94_1`), trace flags (`"T"`), and sparse/duplicate columns. |
| **Airport_Lookup** | Team lookup table | Maps IATA codes to NOAA station IDs and hub/regional groups | Usable paired set: `SEA` (Hub) vs. `GEG`, `PSC`, `BLI` (Regional). `PAE` has flights without weather; `PUW`, `YKM`, `ALW` have weather without flights. |

## Repository Structure (Target Layout)

- `Data/raw/` — Raw CSV files (`flights_2026_all.csv`, `weather_lcdv2_2026.csv`) kept unchanged.
- `Data/processed/` — Cleaned and joined analysis outputs (such as `Flights_Weather.csv`).
- `Code/` (or root) — Data wrangling scripts, `.Rmd` report, and Part 2 modeling notebook (`.ipynb`).
- `Documentation/` — Data dictionary (`.xlsx`), data flow diagram (`.pptx`), STP worksheet (`.pdf`), and reports.

## Wrangling, Exploration & Modeling Overview

1. **Data Cleaning & Join:** Filter to WA origins and target airports, standardize dates/timestamps, clean NOAA trace/text values and report types, and left-join `Flights` $\rightarrow$ `Airport_Lookup` $\rightarrow$ `Weather` (confirming daily summary vs. hourly-at-or-before-departure alignment).
2. **Exploratory Analysis (Problem Set 3):** Compare departure delay minutes, $\ge 15$-minute delay rate (`delayed_15`), and cancellation rate (`CANCELLED`) across `SEA` and regional airports descriptively (associative, not causal).
3. **Model Building (Part 2):** Evaluate weighted regression / binomial GLM models, standardized PCA with airport interactions, and calendar vs. calendar + weather Random Forest models using date-grouped cross-validation. Verify date coverage whenever re-running after earlier single-month checks.

## How to Run

1. Place raw files in `Data/raw/` and run the cleaning/join pipeline to generate `Data/processed/Flights_Weather.csv`.
2. Knit the Problem Set 3 `.Rmd` report and verify required columns, counts, and plots.
3. Run the Model Building Part 2 `.ipynb` notebook and confirm sample dates and metrics match the report.
