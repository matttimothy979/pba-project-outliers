# Rain and YouBike transfer demand in Taipei (March-December 2023)
# Group Outliers - Programming for Business Analytics
# Inputs (folder data/raw/):
#   - 10 monthly YouBike 2.0 transfer files (2023-03 to 2023-12), from data.gov.tw dataset 169174
#   - 10 monthly CODiS files for station 466920 (Taipei), named 466920-2023-MM.csv

library(tidyverse)
library(broom)
set.seed(2026)

# ---------- 1. Trips: count rentals per day, per hour, per station-day ----------
trip_files <- list.files("data/raw", pattern = "YouBike", full.names = TRUE)
trips <- map_dfr(trip_files, ~ read_csv(.x, col_select = c("借車時間", "借車站", "還車站", "租借時數"),
                                        col_types = cols(.default = "c"))) |>
  transmute(time = ymd_hms(str_sub(借車時間, 1, 19)), station = 借車站,
            date = as_date(time), hour = hour(time),
            minutes = period_to_seconds(hms(租借時數)) / 60,
            length = cut(minutes, c(-Inf, 10, 30, Inf), labels = c("short", "medium", "long")),
            round_trip = 借車站 == 還車站)
nrow(trips)   # 6,151,559 rides

daily_trips   <- trips |> count(date, name = "trips")
hourly_trips  <- trips |> count(date, hour, name = "trips")
station_trips <- trips |> count(station, date, name = "trips")

# ---------- 2. Rain: CWA CODiS daily data, Taipei station 466920 ----------
rain_files <- list.files("data/raw", pattern = "466920-2023", full.names = TRUE)
rain <- map_dfr(rain_files, function(f) {
  month <- str_extract(f, "2023-\\d{2}")
  read_csv(f, skip = 1, col_types = cols(.default = "c")) |>
    transmute(date = ymd(paste0(month, "-", ObsTime)),
              precip_mm = as.numeric(if_else(Precp == "T", "0.05", Precp)),  # T = trace (< 0.1 mm)
              temp_c = as.numeric(Temperature))
})

# ---------- 3. Calendar and treatment ----------
holidays <- ymd(c("2023-04-03", "2023-04-04", "2023-04-05", "2023-06-22", "2023-06-23",
                  "2023-09-29", "2023-10-09", "2023-10-10"))
makeup   <- ymd(c("2023-03-25", "2023-06-17", "2023-09-23"))
typhoon  <- ymd(c("2023-08-03", "2023-09-03", "2023-10-04"))   # Khanun, Haikui, Koinu

add_calendar <- function(df) {
  df |> left_join(rain, by = "date") |>
    mutate(rainy    = as.integer(precip_mm >= 1),
           rain_cat = factor(case_when(precip_mm < 1 ~ "Dry", precip_mm < 10 ~ "Light", TRUE ~ "Heavy"),
                             levels = c("Dry", "Light", "Heavy")),
           weekday  = wday(date, label = TRUE, week_start = 1),
           week     = factor(isoweek(date)),
           holiday  = as.integer(date %in% holidays),
           workday  = as.integer((wday(date, week_start = 1) <= 5 & !date %in% holidays) | date %in% makeup))
}

daily <- daily_trips |> add_calendar() |> filter(!date %in% typhoon) |> mutate(log_trips = log(trips))
pct <- function(b) 100 * (exp(b) - 1)

# ---------- 4. Main models ----------
m1 <- lm(log_trips ~ rainy, data = daily)
m2 <- lm(log_trips ~ rainy + weekday + holiday + week, data = daily)
m3 <- lm(log_trips ~ rain_cat + weekday + holiday + week, data = daily)

# Week-block bootstrap: resample whole weeks so days of the same week stay together
boot_once <- function(formula, term) {
  weeks <- sample(unique(daily$week), replace = TRUE)
  bd <- map2_dfr(weeks, seq_along(weeks), ~ daily |> filter(week == .x) |> mutate(week = factor(.y)))
  coef(lm(formula, data = bd))[term]
}
boot_m2 <- replicate(1000, boot_once(log_trips ~ rainy + weekday + holiday + week, "rainy"))

main_table <- tibble(
  model  = c("Raw difference", "With calendar controls"),
  effect = pct(c(coef(m1)["rainy"], coef(m2)["rainy"])),
  p      = c(tidy(m1)$p.value[2], tidy(m2)$p.value[2]))
main_table
pct(quantile(boot_m2, c(.025, .975)))          # 95% CI for m2
pct(coef(m3)[c("rain_catLight", "rain_catHeavy")])

# ---------- 5. Robustness ----------
robust <- list(
  "Same weekday, same month" = lm(log_trips ~ rainy + month(date, label = TRUE):weekday + holiday, data = daily),
  "No holidays"        = lm(log_trips ~ rainy + weekday + week, data = filter(daily, holiday == 0)),
  "Workdays only"      = lm(log_trips ~ rainy + weekday + week, data = filter(daily, workday == 1)),
  "Mar-Jun"            = lm(log_trips ~ rainy + weekday + holiday + week, data = filter(daily, date <  ymd("2023-07-01"))),
  "Jul-Dec"            = lm(log_trips ~ rainy + weekday + holiday + week, data = filter(daily, date >= ymd("2023-07-01"))),
  "Temperature control"= lm(log_trips ~ rainy + temp_c + I(temp_c^2) + weekday + holiday + week, data = daily),
  "Without 4 Dec"      = lm(log_trips ~ rainy + weekday + holiday + week, data = filter(daily, date != ymd("2023-12-04"))))
map_dfr(robust, ~ tidy(.x) |> filter(term == "rainy"), .id = "check") |> mutate(effect = pct(estimate))
pct(coef(lm(log_trips ~ I(precip_mm / 10) + weekday + holiday + week, data = daily))[2])   # per 10 mm

# ---------- 6. Stations: MRT exits vs others, and station-by-station effects ----------
keep <- station_trips |> group_by(station) |>
  summarise(total = sum(trips), first = min(date), last = max(date)) |>
  filter(total >= 1000, first < ymd("2023-04-01"), last >= ymd("2023-12-01")) |> pull(station)

panel <- expand_grid(station = keep, date = daily$date) |>
  left_join(station_trips, by = c("station", "date")) |>
  mutate(trips = replace_na(trips, 0), y = log(trips + 1), hub = as.integer(str_detect(station, "捷運"))) |>
  left_join(select(daily, date, rainy), by = "date")

# Station and date fixed effects (two-way demeaning), then rainy x MRT-exit interaction
panel <- panel |> mutate(x = rainy * hub) |>
  group_by(station) |> mutate(y_s = y - mean(y), x_s = x - mean(x)) |>
  group_by(date)    |> mutate(y_d = y_s - mean(y_s), x_d = x_s - mean(x_s)) |> ungroup()
m_hub <- lm(y_d ~ 0 + x_d, data = panel)
100 * coef(m_hub)   # extra % points for MRT exits on rainy days

station_effects <- panel |> left_join(select(daily, date, weekday, holiday, week), by = "date") |>
  group_by(station, hub) |>
  summarise(effect = pct(coef(lm(y ~ rainy + weekday + holiday + week))["rainy"]),
            trips = sum(trips), .groups = "drop")
station_effects |> group_by(hub) |> summarise(median_effect = median(effect))
station_effects |> filter(trips >= 5000) |> arrange(effect) |> slice(c(1:10, (n() - 9):n()))

# ---------- 7. Hours: rain effect by hour, workdays vs weekends ----------
hour_effects <- hourly_trips |> complete(date, hour = 0:23, fill = list(trips = 0)) |>
  inner_join(select(daily, date, rainy, weekday, week, workday), by = "date") |>
  group_by(workday, hour) |>
  summarise(effect = pct(coef(lm(log(trips + 1) ~ rainy + weekday + week))["rainy"]), .groups = "drop")
hour_effects |> filter(hour >= 6) |> pivot_wider(names_from = hour, values_from = effect)

# ---------- 8. Kinds of trips: short vs long, round trips vs A-to-B ----------
type_daily <- trips |>
  mutate(kind = if_else(round_trip, "round_trip", "a_to_b")) |>
  count(date, length) |> pivot_wider(names_from = length, values_from = n) |>
  left_join(trips |> count(date, round_trip) |>
              pivot_wider(names_from = round_trip, values_from = n, names_prefix = "rt_"), by = "date") |>
  inner_join(select(daily, date, rainy, weekday, holiday, week, workday), by = "date")
for (k in c("short", "medium", "long", "rt_FALSE", "rt_TRUE")) {
  f <- as.formula(paste0("log(", k, ") ~ rainy + weekday + holiday + week"))
  cat(k, round(pct(coef(lm(f, data = type_daily))["rainy"]), 1), "\n")
}
# Is the difference real? Model the ratio long/short directly
summary(lm(log(long / short) ~ rainy + weekday + holiday + week, data = type_daily))$coefficients["rainy", ]

# ---------- 9. Commuter vs leisure stations: weekend share of each station's rides ----------
off_share <- station_trips |> filter(station %in% keep) |>
  inner_join(select(daily, date, workday), by = "date") |>
  group_by(station) |> summarise(off_share = sum(trips[workday == 0]) / sum(trips))
station_effects <- station_effects |> left_join(off_share, by = "station") |>
  mutate(quartile = ntile(off_share, 4),
         campus = str_detect(station, "臺大|台大|師大|科大|大學|校區|學院"))
station_effects |> group_by(quartile) |> summarise(weekend_share = mean(off_share), median_effect = median(effect))
summary(lm(effect ~ I(off_share * 10), data = station_effects))$coefficients   # per +10 pp weekend share
station_effects |> group_by(campus) |> summarise(n = n(), median_effect = median(effect))

# ---------- 10. Workdays vs weekends ----------
coef(lm(log_trips ~ rainy * workday + weekday + holiday + week, data = daily))[c("rainy", "rainy:workday")]
