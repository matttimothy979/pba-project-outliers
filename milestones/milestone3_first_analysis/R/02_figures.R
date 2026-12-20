# 02_figures.R
# Builds the Milestone 3 figures from data/fhvhv_daily.csv
# (made by R/01_download_and_subset.R).
#
# Run from the repo root:  source("R/02_figures.R")

library(tidyverse)
library(lubridate)
library(scales)

toll_start <- as.Date("2025-01-05")
dir.create("figures", showWarnings = FALSE)

daily <- read_csv("data/fhvhv_daily.csv", show_col_types = FALSE) |>
  filter(company %in% c("Uber", "Lyft"))

# Weekly totals (weeks start Sunday, so the toll's first week, Jan 5, starts a week)
weekly <- daily |>
  mutate(week = floor_date(date, "week", week_start = 7)) |>
  group_by(week, zone_group) |>
  summarize(across(starts_with(c("n_", "sum_")), sum), .groups = "drop") |>
  mutate(
    share_charged   = n_cbd_charged / n_trips,
    avg_fee         = sum_cbd_fee / n_trips,
    fare_per_mile   = sum_fare / sum_miles,
    pay_per_mile    = sum_driver_pay / sum_miles,
    driver_share    = sum_driver_pay / sum_fare,
    avg_tip         = sum_tips / n_trips,
    avg_wait        = sum_wait_min / n_trips
  )

# Drop partial first and last weeks
full_weeks <- daily |>
  mutate(week = floor_date(date, "week", week_start = 7)) |>
  distinct(week, date) |>
  count(week) |>
  filter(n == 7) |>
  pull(week)
weekly <- filter(weekly, week %in% full_weeks)

group_colors <- c("Into zone" = "#C0392B", "Outside zone" = "#2C3E50")
all_colors   <- c(group_colors, "Within zone" = "#E67E22", "Out of zone" = "#7F8C8D")

# Figure 1: who is charged the toll, and when ---------------------------------
fig1 <- weekly |>
  ggplot(aes(week, share_charged, color = zone_group)) +
  geom_vline(xintercept = toll_start, linetype = "dashed", color = "grey40") +
  geom_line(linewidth = 0.9) +
  geom_point(size = 1.5) +
  scale_color_manual(values = all_colors) +
  scale_y_continuous(labels = percent_format()) +
  labs(title = "Share of Uber/Lyft trips charged the congestion relief zone fee",
       subtitle = "Weekly; dashed line = toll starts (Jan 5, 2025)",
       x = NULL, y = "Trips charged the CBD fee", color = "Trip type") +
  theme_minimal(base_size = 11) +
  theme(legend.position = "bottom")

ggsave("figures/fig1_toll_takeup.png", fig1, width = 7, height = 4, dpi = 300)

# Figure 2: outcomes for trips into the zone vs. trips outside it -------------
outcome_labels <- c(
  fare_per_mile = "Base fare per mile ($)",
  pay_per_mile  = "Driver pay per mile ($)",
  avg_tip       = "Average tip ($)",
  avg_wait      = "Average wait time (min)"
)

fig2 <- weekly |>
  filter(zone_group %in% names(group_colors)) |>
  select(week, zone_group, all_of(names(outcome_labels))) |>
  pivot_longer(-c(week, zone_group), names_to = "outcome") |>
  mutate(outcome = factor(outcome_labels[outcome], levels = outcome_labels)) |>
  ggplot(aes(week, value, color = zone_group)) +
  geom_vline(xintercept = toll_start, linetype = "dashed", color = "grey40") +
  geom_line(linewidth = 0.8) +
  geom_point(size = 1.2) +
  facet_wrap(~ outcome, scales = "free_y", ncol = 2) +
  scale_color_manual(values = group_colors) +
  labs(title = "Uber/Lyft trips into the toll zone vs. trips outside it",
       subtitle = "Weekly averages; dashed line = toll starts (Jan 5, 2025)",
       x = NULL, y = NULL, color = "Trip type") +
  theme_minimal(base_size = 11) +
  theme(legend.position = "bottom")

ggsave("figures/fig2_outcome_trends.png", fig2, width = 8, height = 6, dpi = 300)

# Numbers for the write-up: pre vs. post means and the raw difference-in-differences
summary_table <- daily |>
  filter(zone_group %in% names(group_colors)) |>
  mutate(period = if_else(date >= toll_start, "Post", "Pre")) |>
  group_by(zone_group, period) |>
  summarize(trips          = sum(n_trips),
            share_charged  = sum(n_cbd_charged) / sum(n_trips),
            avg_fee        = sum(sum_cbd_fee) / sum(n_trips),
            fare_per_mile  = sum(sum_fare) / sum(sum_miles),
            pay_per_mile   = sum(sum_driver_pay) / sum(sum_miles),
            driver_share   = sum(sum_driver_pay) / sum(sum_fare),
            avg_tip        = sum(sum_tips) / sum(n_trips),
            share_tipped   = sum(n_tipped) / sum(n_trips),
            avg_wait       = sum(sum_wait_min) / sum(n_trips),
            avg_miles      = sum(sum_miles) / sum(n_trips),
            .groups = "drop")

write_csv(summary_table, "figures/summary_pre_post.csv")
print(summary_table, width = Inf)
