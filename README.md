# pba-project-outliers
## Team name: Outliers

## Matthew Timothy H. 113006437
## Farrell Army S. 113034066
## Sean Elbert H. 113006403

## We plan to use NYC Taxi & Limousine Commission trip records to measure who bears the cost of New York’s congestion toll, introduced on January 5, 2025. Using a difference-in-differences design, we will compare Uber and Lyft trips into the toll zone with similar trips elsewhere to estimate the toll’s effect on fares, driver pay, tips, and wait times.

## Milestone 3: how to reproduce the figures

Run these from the repo root in R:

1. `install.packages(c("duckdb", "DBI", "tidyverse", "scales"))`
2. `source("R/01_download_and_subset.R")` downloads the TLC Uber/Lyft trip files (Nov 2024 to Feb 2025, about 2 GB) into `data/raw/`, which git ignores. It writes the small analysis file `data/fhvhv_daily.csv`.
3. `source("R/02_figures.R")` saves the figures to `figures/` and a pre/post summary table to `figures/summary_pre_post.csv`.

`data/codebook.md` describes every variable.
