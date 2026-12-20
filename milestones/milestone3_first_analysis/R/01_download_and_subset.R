# 01_download_and_subset.R
# Downloads NYC TLC High-Volume FHV (Uber/Lyft) trip records and collapses them
# to a small daily file for analysis. Raw parquet files go to data/raw/ (ignored
# by git); the output data/fhvhv_daily.csv is small and is committed.
#
# Run from the repo root:  source("R/01_download_and_subset.R")
# Needs: install.packages(c("duckdb", "DBI", "readr", "dplyr"))
# Note: each month is roughly 450-500 MB, so the four default months need ~2 GB.

library(DBI)
library(duckdb)
library(readr)
library(dplyr)

months <- c("2024-11", "2024-12", "2025-01", "2025-02")
start  <- "2024-11-01"
end    <- "2025-03-01"

raw_dir <- "data/raw"
dir.create(raw_dir, recursive = TRUE, showWarnings = FALSE)
options(timeout = 3600)  # large files: allow up to 1 hour per download

base_url <- "https://d37ci6vzurychx.cloudfront.net/trip-data/fhvhv_tripdata_"
files <- file.path(raw_dir, paste0("fhvhv_tripdata_", months, ".parquet"))

for (i in seq_along(months)) {
  if (!file.exists(files[i])) {
    message("Downloading ", months[i], " ...")
    download.file(paste0(base_url, months[i], ".parquet"), files[i], mode = "wb")
  }
}

# Taxi zone names (small file, committed)
if (!file.exists("data/taxi_zone_lookup.csv")) {
  download.file("https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv",
                "data/taxi_zone_lookup.csv", mode = "wb")
}

# Fill the SQL templates
crz_ids  <- read_csv("R/crz_zones.csv", show_col_types = FALSE)$LocationID
fill_sql <- function(path) {
  sql <- paste(readLines(path), collapse = "\n")
  sql <- gsub("{files}", paste0("'", files, "'", collapse = ", "), sql, fixed = TRUE)
  sql <- gsub("{crz}",   paste(crz_ids, collapse = ", "), sql, fixed = TRUE)
  sql <- gsub("{start}", start, sql, fixed = TRUE)
  gsub("{end}", end, sql, fixed = TRUE)
}

con <- dbConnect(duckdb())

message("Collapsing trips to daily totals (takes a few minutes) ...")
daily <- dbGetQuery(con, fill_sql("R/subset_daily.sql"))
write_csv(daily, "data/fhvhv_daily.csv")

message("Checking where the CBD fee is actually charged ...")
zone_check <- dbGetQuery(con, fill_sql("R/zone_fee_check.sql")) |>
  mutate(in_crz_list = DOLocationID %in% crz_ids)
write_csv(zone_check, "data/zone_fee_check.csv")

dbDisconnect(con, shutdown = TRUE)

# Quick sanity check: zones on our list should be charged, others mostly not
zone_check |>
  group_by(in_crz_list) |>
  summarize(zones = n(), trips = sum(n_trips),
            share_charged = weighted.mean(share_charged, n_trips)) |>
  print()

message("Done: data/fhvhv_daily.csv (", nrow(daily), " rows)")
