"""Step 4: does rain relieve the drain problem from our earlier Leadership course report?
Drain = rentals minus returns at a station on a day (net bikes lost).
Run from the repo root after 01_prepare_data.py:  python python/04_drain.py"""
import glob, numpy as np, pandas as pd, statsmodels.formula.api as smf
pct = lambda b: 100 * (np.exp(b) - 1)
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

daily = f.groupby("date").agg(imbalance=("net", lambda s: s.abs().sum()), trips=("out", "sum")).reset_index().merge(cal, on="date")
for y in ["trips", "imbalance"]:
    m = smf.ols(f"np.log({y}) ~ rainy + C(wd) + holiday + C(week)", daily).fit(cov_type="HC2")
    print(f"{y}: {pct(m.params.rainy):.1f}% on rainy days (p = {m.pvalues.rainy:.2g})")
daily["per_ride"] = daily.imbalance / daily.trips
m = smf.ols("np.log(per_ride) ~ rainy + C(wd) + holiday + C(week)", daily).fit(cov_type="HC2")
print(f"imbalance per ride: {pct(m.params.rainy):+.1f}% on rainy days (p = {m.pvalues.rainy:.2g})")

st = f.reset_index().merge(cal, on="date")
top = st.groupby("station").net.mean().sort_values(ascending=False).head(10).index
rows = []
for s in top:
    g = st[st.station == s]; b = smf.ols("net ~ rainy + C(wd) + holiday + C(week)", g).fit().params.rainy
    rows.append((s, round(g.net.mean(), 1), round(b, 1), round(100 * b / g.net.mean(), 1)))
print(pd.DataFrame(rows, columns=["station", "mean net outflow", "rainy-day change", "% change"]).to_string(index=False))
