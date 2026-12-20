"""Step 4: does rain change the drain ratio from our earlier Leadership course report?
Drain ratio = (rentals - returns) per dock per day, as in Joely et al. (2026).
Run from the repo root after 01_prepare_data.py:  python python/04_drain.py"""
import glob, json, numpy as np, pandas as pd, statsmodels.formula.api as smf
x = pd.concat(pd.read_csv(f, usecols=["借車站", "還車站", "借車日期"], dtype=str) for f in sorted(glob.glob("data/raw/*YouBike*.csv")))
x["date"] = pd.to_datetime(x["借車日期"])
out = x.groupby(["借車站", "date"]).size().rename("out"); inn = x.groupby(["還車站", "date"]).size().rename("in")
out.index.names = inn.index.names = ["station", "date"]
f = pd.concat([out, inn], axis=1).fillna(0); f["net"] = f.out - f["in"]

rain = pd.read_csv("data/derived/rain.csv", parse_dates=["date"])
hol = pd.to_datetime(["2023-04-03", "2023-04-04", "2023-04-05", "2023-06-22", "2023-06-23", "2023-09-29", "2023-10-09", "2023-10-10"])
typhoon = pd.to_datetime(["2023-08-03", "2023-09-03", "2023-10-04"])
cal = rain.assign(rainy=(rain.precip_mm >= 1).astype(int), wd=rain.date.dt.dayofweek,
                  week=rain.date.dt.isocalendar().week.astype(int), holiday=rain.date.isin(hol).astype(int))
cal = cal[~cal.date.isin(typhoon)]

# docks per station (YouBike station snapshot, 24 July 2024)
sites = pd.read_csv("data/youbike_stations_2024-07-24.csv"); slots = pd.read_csv("data/youbike_docks_2024-07-24.csv")
docks = slots.groupby("sno").total.max().rename("docks").reset_index().merge(sites[["sno", "sna"]], on="sno")
docks["station"] = docks.sna.str.replace("YouBike2.0_", "", regex=False)
docks = docks.groupby("station").docks.max()

# balanced station-day panel (every study day, zero if no activity), drain ratio per station-day
f = f.reset_index(); f["key"] = f.station.str.replace(r"_\d+$", "", regex=True)
f = f[f.key.isin(docks.index)]
grid = pd.MultiIndex.from_product([f.station.unique(), cal.date], names=["station", "date"])
p = f.set_index(["station", "date"])[["net"]].reindex(grid, fill_value=0).reset_index()
p["key"] = p.station.str.replace(r"_\d+$", "", regex=True); p = p.merge(docks.rename("docks"), left_on="key", right_index=True)
p = p[p.docks > 0]; p["drain"] = p.net / p.docks; p = p.merge(cal, on="date")
print("stations with docks:", p.station.nunique())

st = p.groupby("station").agg(drain=("drain", "mean"), docks=("docks", "first"),
                              dry=("drain", lambda s: s[p.loc[s.index, "rainy"] == 0].mean()),
                              wet=("drain", lambda s: s[p.loc[s.index, "rainy"] == 1].mean()))
def action(v): return "Expand (above 5)" if v > 5 else "Add bikes / rebalance (1 to 5)" if v >= 1 else "Add docks (below -1)" if v < -1 else "Monitor (-1 to 1)"
st["action_dry"], st["action_wet"] = st.dry.map(action), st.wet.map(action)
order = ["Expand (above 5)", "Add bikes / rebalance (1 to 5)", "Monitor (-1 to 1)", "Add docks (below -1)"]
counts = pd.DataFrame({"Dry days": st.action_dry.value_counts(), "Rainy days": st.action_wet.value_counts()}).reindex(order).fillna(0).astype(int)
print(counts)
stay = int(((st.action_dry == order[0]) & (st.action_wet == order[0])).sum()); n_exp = int((st.action_dry == order[0]).sum())
print(f"expand stations on dry days: {n_exp}; still above 5 on rainy days: {stay}")

# rain effect on the drain ratio for the 10 strongest drain stations (same calendar controls)
top = st.sort_values("dry", ascending=False).head(10)
rows = []
for s in top.index:
    g = p[p.station == s]; b = smf.ols("drain ~ rainy + C(wd) + holiday + C(week)", g).fit()
    rows.append((s, int(top.loc[s, "docks"]), round(top.loc[s, "dry"], 1), round(b.params.rainy, 2), round(100 * b.params.rainy / top.loc[s, "dry"], 1), b.pvalues.rainy))
tab = pd.DataFrame(rows, columns=["station", "docks", "drain_ratio_dry", "rainy_change", "pct_change", "p"])
print(tab.to_string(index=False))

# system-wide: total imbalance per dock
sys = p.groupby("date").agg(imb=("net", lambda s: s.abs().sum())).reset_index().merge(cal, on="date")
m = smf.ols("np.log(imb) ~ rainy + C(wd) + holiday + C(week)", sys).fit(cov_type="HC2")
res = {"n_stations": int(p.station.nunique()), "counts": counts.reset_index().values.tolist(), "n_expand": n_exp, "stay_expand": stay,
       "top": tab.values.tolist(), "imbalance_pct": float(100 * (np.exp(m.params.rainy) - 1)), "imbalance_p": float(m.pvalues.rainy)}
json.dump(res, open("data/derived/drain.json", "w"), ensure_ascii=False, default=float, indent=1)
print("system imbalance change:", round(res["imbalance_pct"], 1))
