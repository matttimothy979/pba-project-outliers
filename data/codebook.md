# Codebook

## taipei_rain_466920_2023.csv
Daily weather at CWA station 臺北 (466920), 1 March to 31 December 2023 (source: CODiS).
- `date`: calendar date
- `precip_mm`: daily rainfall in mm; trace rainfall ("T", under 0.1 mm) coded as 0.05
- `temp_c`: daily mean temperature, °C

## transfer_trips_daily_2023.csv
Daily count of YouBike 2.0 transfer rides in Taipei (source: data.gov.tw dataset 169174).
- `date`: rental date
- `trips`: number of transfer rides started that day

## station_rain_effects.csv
Station-level rain effects for the 682 stations with at least 1,000 rides that were active from March to December 2023.
- `station`: station name
- `hub`: 1 if the station is at an MRT exit (name contains 捷運)
- `pct`: estimated % change in rides on rainy days (same weekday, week and holiday controls)
- `trips`: total rides in the study period
- `off_share`: share of the station's rides on weekends and holidays
- `type`: station type from name keywords (university campus, leisure/riverside/park, MRT exit, neighbourhood/other)
- `off_q`: quartile of `off_share`

## youbike_stations_2024-07-24.csv
YouBike station list (snapshot of 24 July 2024) from https://github.com/tses89214/youbike-historical-data, used only for station locations on the map.
- `sna`: station name (prefixed `YouBike2.0_`)
- `latitude`, `longitude`: station location

## youbike_docks_2024-07-24.csv
Dock snapshot for the same day, same source. `sno`: station number; `total`: number of docks (we use the maximum per station). Used for the drain ratio.

## taipei_districts.geo.json
Taipei City district boundaries (12 districts) from https://github.com/g0v/twgeojson, used only as the map background.

## Definitions
- **Rainy day:** daily rainfall of 1 mm or more. Light rain: 1–10 mm. Heavy rain: 10 mm or more.
- **Excluded days:** typhoon days 2023-08-03 (Khanun), 2023-09-03 (Haikui), 2023-10-04 (Koinu).
- **Short / medium / long ride:** under 10 / 10–30 / over 30 minutes.
- **Drain ratio:** (rentals − returns) per dock per day, as in our earlier Leadership report.
- **Round trip:** bike returned to the station where it was rented.
