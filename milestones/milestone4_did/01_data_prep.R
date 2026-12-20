# 01_data_prep.R
# Team Outliers: builds the zone-week panel used in Milestone 4.
#
# What it does:
#   1. Downloads NYC TLC trip records (yellow taxi + Uber/Lyft, Dec 2024 - Jan 2025)
#      one file at a time, counts the trips, then deletes the file to save space.
#   2. Counts trips by drop-off zone and day without loading whole files into memory.
#   3. Flags the zones inside the Congestion Relief Zone (CRZ) using the toll itself:
#      a zone is "inside" if at least 90% of Uber/Lyft trips ending there after
#      Jan 5, 2025 were charged the congestion fee.
#   4. Saves the small file data/zone_week.csv, which is committed to GitHub.
#
# Run once from the project folder: source("01_data_prep.R")
# It downloads about 1 GB in total, but never keeps more than one file (~0.5 GB) on disk.

library(tidyverse)
library(lubridate)
library(arrow)

options(timeout = 3600)  # allow slow downloads

months   <- c("2024-12", "2025-01")
base_url <- "https://d37ci6vzurychx.cloudfront.net/trip-data/"
dir.create("data/raw", recursive = TRUE, showWarnings = FALSE)

zones_file <- "data/raw/taxi_zone_lookup.csv"
if (!file.exists(zones_file)) {
  download.file("https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv",
                zones_file, mode = "wb")
}
zones <- read_csv(zones_file, show_col_types = FALSE)

# ---- 2. Count trips by drop-off zone and day ----
count_trips <- function(file, time_col) {
  ds <- open_dataset(file) |>
    rename(dropoff = all_of(time_col), zone = DOLocationID)

  # The congestion fee column only exists in files from 2025 onwards
  if ("cbd_congestion_fee" %in% names(ds)) {
    ds <- ds |> mutate(fee = as.integer(cbd_congestion_fee > 0))
  } else {
    ds <- ds |> mutate(fee = 0L)
  }

  ds |>
    mutate(date = as.Date(dropoff)) |>
    group_by(zone, date) |>
    summarize(trips = n(), fee_trips = sum(fee, na.rm = TRUE)) |>
    collect()
}

# Download one file, count its trips, delete it, then move on to the next file
download_count_delete <- function(type, m, time_col) {
  file <- paste0(type, "_tripdata_", m, ".parquet")
  dest <- file.path("data/raw", file)
  download.file(paste0(base_url, file), dest, mode = "wb")
  counts <- count_trips(dest, time_col)
  gc()                               # release the file so Windows lets us delete it
  suppressWarnings(file.remove(dest))
  counts
}

yellow_daily <- map(months, \(m)
  download_count_delete("yellow", m, "tpep_dropoff_datetime")) |>
  list_rbind()

hv_daily <- map(months, \(m)
  download_count_delete("fhvhv", m, "dropoff_datetime")) |>
  list_rbind()

# ---- 3. Weekly panel (weeks start on Sunday; the toll started Sunday, Jan 5, 2025) ----
to_weekly <- function(daily) {
  daily |>
    filter(date >= ymd("2024-12-01"), date <= ymd("2025-01-25")) |>  # full weeks only
    mutate(week = floor_date(date, "week", week_start = 7)) |>
    group_by(zone, week) |>
    summarize(trips = sum(trips), fee_trips = sum(fee_trips), .groups = "drop")
}

yellow_week <- to_weekly(yellow_daily) |>
  rename(yellow_trips = trips) |>
  select(zone, week, yellow_trips)

hv_week <- to_weekly(hv_daily) |>
  rename(hv_trips = trips, hv_fee_trips = fee_trips)

# ---- 4. Which zones are inside the toll zone? ----
crz_zones <- hv_week |>
  filter(week >= ymd("2025-01-05")) |>
  group_by(zone) |>
  summarize(fee_share = sum(hv_fee_trips) / sum(hv_trips)) |>
  mutate(crz = as.integer(fee_share >= 0.9))

# ---- 5. Combine and save ----
zone_week <- full_join(yellow_week, hv_week, by = c("zone", "week")) |>
  replace_na(list(yellow_trips = 0, hv_trips = 0, hv_fee_trips = 0)) |>
  left_join(crz_zones, by = "zone") |>
  left_join(zones, by = c("zone" = "LocationID")) |>
  select(zone, borough = Borough, zone_name = Zone, week,
         yellow_trips, hv_trips, fee_share, crz)

write_csv(zone_week, "data/zone_week.csv")

zone_week |> distinct(zone, borough, zone_name, crz) |> count(borough, crz)
