# Codebook

## Source

NYC Taxi & Limousine Commission (TLC) High-Volume For-Hire Vehicle (HVFHV) trip records, November 2024 to February 2025, from https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page. These are trip-level records for Uber (`HV0003`) and Lyft (`HV0005`).

The raw monthly parquet files (about 500 MB each) are **not** in the repo. `R/01_download_and_subset.R` downloads them into `data/raw/` (git-ignored) and collapses them into the small files below.

Treatment: the Central Business District (CBD) congestion toll, which started on **January 5, 2025**. For HVFHV trips that enter, start in, or end in the Congestion Relief Zone (Manhattan below 60th St), it is charged as a separate `cbd_congestion_fee` line item.

## `data/fhvhv_daily.csv`

One row per **date × company × zone group**. All dollar columns are in USD and are *totals* for that row, so divide by `n_trips` (or `sum_miles`) to get averages. This keeps weekly and pre/post averages exact.

| Variable | Description |
|---|---|
| `date` | Pickup date |
| `company` | `Uber` (HV0003), `Lyft` (HV0005) or `Other` |
| `zone_group` | `Into zone`: pickup outside the zone, drop-off inside (**treated**). `Outside zone`: pickup and drop-off both outside (**comparison**). `Within zone`: both inside. `Out of zone`: pickup inside, drop-off outside |
| `n_trips` | Number of trips |
| `sum_fare` | Sum of `base_passenger_fare` (fare before tolls, taxes, fees and tips) |
| `sum_driver_pay` | Sum of `driver_pay` (net driver pay, excluding tolls and tips) |
| `sum_tips` | Sum of `tips` |
| `n_tipped` | Trips with a tip greater than 0 |
| `sum_miles` | Sum of `trip_miles` |
| `sum_wait_min` | Sum of wait time in minutes (`pickup_datetime` minus `request_datetime`) |
| `sum_cbd_fee` | Sum of `cbd_congestion_fee` (0 before January 2025, when the column did not exist) |
| `n_cbd_charged` | Trips with `cbd_congestion_fee` greater than 0 |

**Filters applied to raw trips:** fare > 0, driver pay > 0, 0 < trip miles < 100, request time present, and wait time between 0 and 60 minutes.

## `data/zone_fee_check.csv`

For trips after January 5, 2025 that start outside the zone, the share charged the CBD fee by drop-off zone. It is used to check the zone list in `R/crz_zones.csv`.

| Variable | Description |
|---|---|
| `DOLocationID` | TLC taxi zone ID of the drop-off |
| `n_trips` | Trips |
| `share_charged` | Share of those trips with `cbd_congestion_fee` > 0 |
| `in_crz_list` | Whether the zone is on our Congestion Relief Zone list |

## `R/crz_zones.csv`

The TLC taxi zone IDs we treat as the Congestion Relief Zone (Manhattan below 60th St).

## `data/taxi_zone_lookup.csv`

TLC lookup table from zone ID to borough and zone name.
