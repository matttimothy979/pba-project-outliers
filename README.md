# pba-project-outliers

**Team Outliers**, Programming for Business Analytics (Prof. Jaewon Yoo), National Tsing Hua University

- Matthew Timothy Handoyo (113006437)
- Sean Elbert (113006403)
- Farrel Army S. (113034066)

## Rain and the Last Mile: How Rainfall Affects YouBike Transfer Ridership Across Trip Types and Stations in Taipei

**Research question:** How does rain change ridership across different YouBike trips and stations in Taipei, and what do the differences tell us?

We treat rain as a natural experiment. Nobody controls whether it rains, so comparing rainy and dry days that are otherwise alike (same weekday, same week, same holiday status) measures what rain does to ridership. We then test, against hypotheses drawn from theory and earlier studies, which kinds of trips and stations keep their riders.

### Key findings (6.15 million transfer rides, March–December 2023)

| | Effect of a rainy day |
|---|---|
| All transfer rides | **−20.6%** (95% CI −26.1% to −16.0%), about 4,400 rides a day |
| Same weekday, same month comparison | −20.7% |
| Short rides (< 10 min) | −17.4% |
| Long rides (> 30 min) | −33.5% |
| Round trips (same station) | −24.9% |
| University campus stations (median) | −17.0% |
| Most leisure-oriented stations | up to −49% |
| Workdays vs weekends | −20.7% vs −20.9% (no difference) |
| MRT exit stations vs others | no difference |

Rain removes trips that are optional or have a dry alternative, and barely touches the short last-mile trips people need.

### Repository structure

```
R/rain_analysis.R      Full analysis in R: reads raw files, produces every estimate and table
python/                Data preparation, estimates and all report figures (scripts 01-05)
data/                  Small derived data (daily rain, daily rides, station-level effects) + codebook
figures/               All report figures
report/                Final report (PDF and Word)
milestones/            Milestones 1-4 (earlier NYC congestion pricing work)
```

### Data sources

- YouBike 2.0 transfer card records, 2023, Taipei City DOT: https://data.gov.tw/dataset/169174
- Daily weather, station 臺北 (466920), Central Weather Administration CODiS: https://codis.cwa.gov.tw/StationData
- YouBike monthly usage in Taipei City, Taipei City DOT: https://data.gov.tw/dataset/135775
- Station locations for the map: YouBike station list snapshot, 24 July 2024, from https://github.com/tses89214/youbike-historical-data (`data/youbike_stations_2024-07-24.csv`)

### How to reproduce

1. Download the 10 monthly transfer files (2023-03 to 2023-12) and put them in `data/raw/` with "YouBike" in each file name (raw files are about 700 MB and are not stored in the repo).
2. Download the 10 monthly CODiS daily files for station 466920 and save them in `data/raw/` as `466920-2023-MM.csv`.
3. Tables and estimates: open `pba-project-outliers.Rproj` and run `R/rain_analysis.R` (packages: tidyverse, broom).
4. Figures: from the repo root run, in order, `python python/01_prepare_data.py`, `python python/02_estimates.py`, `python python/03_subgroups.py`, `python python/04_drain.py` and `python python/05_report_figures.py` (packages: pandas, numpy, statsmodels, matplotlib). The report figures are written to `figures/`. Figure 8 is reproduced from our earlier Leadership course report.
