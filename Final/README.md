# DATA 422 Team 1 Final: Shiny app (Python)

Team: Sanchez, Ibrahim, Edmond

Question: how does weather sensitivity of flight delays and cancellations differ between a large hub (SEA) and
regional airports (GEG, PSC, BLI), January 1 to July 31, 2026?

## Run it

```
pip install -r requirements.txt
shiny run app.py
```

Then open the address it prints (usually http://127.0.0.1:8000). The app reads `data/airport_days.csv`
(848 rows, one per airport per day), which was built from the BTS flight records and NOAA hourly weather
used in Model Building Part 2.

## What is in the app
- **Overview** (first tab): question, data, headline findings.
- **Visualizations**: 5 charts controlled by 6 widgets (airports, outcome, date range, weather measure, minimum flights, exclude March 13).
- **Tables**: interactive airport-day data table and a summary table.
- **Model**: weighted least squares regression you can change (outcome, airport group, weather terms, March 13 handling) with a table and 95% interval plot.

Main file: `Team1_Sanchez_Ibrahim_Edmond_Final.py` (`app.py` just loads it).
