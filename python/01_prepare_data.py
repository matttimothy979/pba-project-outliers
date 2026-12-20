"""Step 1: build the daily tables used for the figures.
Run from the repo root:  python python/01_prepare_data.py
Needs the raw files in data/raw/ (see README)."""
import glob, re, pandas as pd
import os; os.makedirs("data/derived", exist_ok=True)
O = "data/derived/"

# Rides
parts = []
for f in sorted(glob.glob("data/raw/*YouBike*.csv")):
    x = pd.read_csv(f, usecols=["借車時間", "借車站", "還車站", "租借時數"], dtype=str)
    x["t"] = pd.to_datetime(x["借車時間"].str[:19])
    mins = pd.to_timedelta(x["租借時數"], errors="coerce").dt.total_seconds() / 60
    x["dur"] = pd.cut(mins, [-1, 10, 30, 1e9], labels=["short", "medium", "long"])
    x["loop"] = x["借車站"] == x["還車站"]
    parts.append(x[["t", "借車站", "dur", "loop"]].rename(columns={"借車站": "station"}))
t = pd.concat(parts); t["date"] = t.t.dt.date; t["hour"] = t.t.dt.hour
print(len(t), "rides")
t.groupby("date").size().rename("trips").to_csv(O + "trips_daily.csv")
t.groupby(["date", "hour"]).size().rename("trips").to_csv(O + "trips_hourly.csv")
t.groupby(["station", "date"]).size().rename("trips").to_csv(O + "trips_station_day.csv")
pd.concat([t.groupby(["date", "dur"]).size().unstack(),
           t[t.loop].groupby("date").size().rename("loop"),
           t[~t.loop].groupby("date").size().rename("a_to_b")], axis=1).to_csv(O + "trips_by_type.csv")

# Rain (CODiS monthly files, station 466920)
rows = []
for f in sorted(glob.glob("data/raw/466920-2023-*.csv")):
    ym = re.search(r"2023-(\d\d)", f).group(1)
    d = pd.read_csv(f, skiprows=[0], dtype=str)
    d["date"] = pd.to_datetime("2023-" + ym + "-" + d.ObsTime.str.zfill(2))
    d["precip_mm"] = d.Precp.replace({"T": "0.05", "--": "0"}).astype(float)   # T = trace
    d["temp_c"] = pd.to_numeric(d.Temperature, errors="coerce")
    rows.append(d[["date", "precip_mm", "temp_c"]])
pd.concat(rows).sort_values("date").to_csv(O + "rain.csv", index=False)
