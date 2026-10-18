# DATA422 Team 1: Data Readme

**Question:** How does weather sensitivity to flight delays and cancellations vary across large hub airports versus smaller regional airports in the U.S.? We study Washington State airports, January 1 to July 9, 2026.

## Data and sources

| Table | Source | Amount |
|---|---|---|
| **Flights** | U.S. Bureau of Transportation Statistics (BTS), Reporting Carrier On-Time Performance (transtats.bts.gov) | 213,466 rows, 20 columns, 7 monthly CSVs (Jan to Jul 2026) |
| **Weather** | NOAA National Centers for Environmental Information, Local Climatological Data v2, found through Data.gov | 95,309 rows, 62 columns, 7 airport stations, one CSV |
| **Airport_Lookup** | Built by the team from BTS airport IDs, NOAA station IDs, and FAA hub classes | 8 rows |

## Special properties

- **Flights:** each row is one flight. The Washington filter keeps flights into or out of the state, so we filter to Washington origins (about 111,000 rows). Delay-cause columns are filled only for flights delayed 15 or more minutes. July ends on July 9.
- **Weather:** hourly reports, daily summaries and monthly summaries share one file, so most columns are mostly empty. Some numbers are stored as text with flags such as "T" for trace. Two column names are duplicated.
- **Coverage gaps:** Pullman-Moscow, Yakima and Walla Walla have weather but no flight records, and Everett has flights but no weather station. The usable set is Seattle (large hub), Spokane, Pasco and Bellingham.

## Proposed wrangling

1. Keep Washington-origin flights and the four airports with both flight and weather data.
2. Parse flight dates and trim both tables to January 1 to July 9, 2026.
3. Drop empty, duplicate and monthly-summary weather columns, and convert flagged text values to numbers.
4. Add a flight ID, and an hour-of-departure field built from the flight date.

## Joins and why

Flights join to Airport_Lookup on `ORIGIN`, then Airport_Lookup joins to Weather on `STATION_ID`. The flight file has no airport weather information, and NOAA files use station IDs rather than airport codes. The lookup table bridges the two and also carries the hub or regional label we compare. We use left joins from Flights so no flight is lost when weather is missing, then count unmatched rows to check join quality. Descriptive statistics and charts are produced before and after the joins.

## Storage

Raw files live unchanged in `Data/raw` on the `main` branch of our private GitHub repo (DATA422_Team1). Cleaned and joined files will be written by R scripts in `Code`, and all documents go in `Documentation`.
