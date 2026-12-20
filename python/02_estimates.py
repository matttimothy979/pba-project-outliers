"""Step 2: main estimates (baseline, intensity, robustness, stations, hours). Run from the repo root: python python/02_estimates.py
Rain and YouBike transfer demand, Taipei, Mar-Dec 2023.
Inputs (data/): trips_daily.csv, trips_hourly.csv, trips_station_day.csv, rain.csv (date, precip_mm)
Outputs (out/): results.json, station_effects.csv, fig1..fig4 PNGs"""
import logging; logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
import os, json, numpy as np, pandas as pd, statsmodels.formula.api as smf
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
os.makedirs("data/derived", exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
CJK = fm.FontProperties(family=["Noto Sans CJK JP","Microsoft JhengHei","PingFang TC","sans-serif"], size=7)
rng = np.random.default_rng(2026); NB = int(os.environ.get("NB", 1000)); R = {}
pct = lambda b: 100 * (np.exp(b) - 1)
NAVY, RED, GREY, BLUE = "#1f3b57", "#c0392b", "#bdbdbd", "#9ecae1"

# ---------------- calendar ----------------
hol = pd.to_datetime(["2023-04-03", "2023-04-04", "2023-04-05", "2023-06-22", "2023-06-23",
                      "2023-09-29", "2023-10-09", "2023-10-10"])
makeup = pd.to_datetime(["2023-03-25", "2023-06-17", "2023-09-23"])
typhoon = pd.to_datetime(["2023-08-03", "2023-09-03", "2023-10-04"])
outage = pd.to_datetime([])  # 4 Dec had 61.5 mm of rain, so it stays in
rain = pd.read_csv("data/derived/rain.csv", parse_dates=["date"])

def cal(df):
    df = df.merge(rain, on="date", how="left")
    df["rainy"] = (df.precip_mm >= 1).astype(int)
    df["rain_cat"] = np.select([df.precip_mm < 1, df.precip_mm < 10], ["Dry", "Light"], "Heavy")
    df["wd"] = df.date.dt.dayofweek
    df["holiday"] = df.date.isin(hol).astype(int)
    df["workday"] = (((df.wd < 5) & ~df.date.isin(hol)) | df.date.isin(makeup)).astype(int)
    df["week"] = df.date.dt.isocalendar().week.astype(int)
    df["drop"] = df.date.isin(typhoon) | df.date.isin(outage)
    return df

daily = cal(pd.read_csv("data/derived/trips_daily.csv", parse_dates=["date"]))
assert daily.precip_mm.notna().all(), "rain data missing for some days"
d = daily[~daily["drop"]].reset_index(drop=True); d["ly"] = np.log(d.trips)
R.update(n_trips=int(daily.trips.sum()), n_days=len(d), n_rainy=int(d.rainy.sum()),
         n_light=int((d.rain_cat == "Light").sum()), n_heavy=int((d.rain_cat == "Heavy").sum()),
         dropped=[str(x.date()) for x in daily.date[daily["drop"]]],
         mean_dry=float(d.trips[d.rainy == 0].mean()), mean_rainy=float(d.trips[d.rainy == 1].mean()),
         rain_dec4=float(daily.loc[daily.date == "2023-12-04", "precip_mm"].iloc[0]),
         rain_typhoon=daily.loc[daily.date.isin(typhoon), ["date", "precip_mm"]].astype(str).values.tolist())

# ---------------- main models ----------------
F1 = "ly ~ rainy"
F2 = "ly ~ rainy + C(wd) + holiday + C(week)"
F3 = "ly ~ C(rain_cat, Treatment('Dry')) + C(wd) + holiday + C(week)"
m1, m2, m3 = (smf.ols(f, d).fit(cov_type="HC2") for f in (F1, F2, F3))

def week_boot(formula, data, terms):
    weeks = data.week.unique(); out = []
    for _ in range(NB):
        s = rng.choice(weeks, len(weeks), replace=True)
        bd = pd.concat([data[data.week == w].assign(week=i) for i, w in enumerate(s)], ignore_index=True)
        try:
            p = smf.ols(formula, bd).fit().params; out.append([p.get(t, np.nan) for t in terms])
        except Exception:
            pass
    a = np.array(out, float); return np.nanpercentile(a, [2.5, 97.5], axis=0)

ci2 = week_boot(F2, d, ["rainy"])[:, 0]
kL, kH = "C(rain_cat, Treatment('Dry'))[T.Light]", "C(rain_cat, Treatment('Dry'))[T.Heavy]"
ci3 = week_boot(F3, d, [kL, kH])
R["m1"] = dict(pct=pct(m1.params.rainy), p=m1.pvalues.rainy, r2=m1.rsquared)
R["m2"] = dict(b=m2.params.rainy, pct=pct(m2.params.rainy), p=m2.pvalues.rainy, r2=m2.rsquared,
               adj_r2=m2.rsquared_adj, ci=[pct(ci2[0]), pct(ci2[1])], n=int(m2.nobs))
R["m3"] = dict(light=pct(m3.params[kL]), p_light=m3.pvalues[kL], ci_light=[pct(ci3[0, 0]), pct(ci3[1, 0])],
               heavy=pct(m3.params[kH]), p_heavy=m3.pvalues[kH], ci_heavy=[pct(ci3[0, 1]), pct(ci3[1, 1])])
R["trips_lost_per_rainy_day"] = float(-R["m2"]["pct"] / 100 * R["mean_dry"])
res = m2.resid.values; R["resid_ac1"] = float(np.corrcoef(res[:-1], res[1:])[0, 1])

# ---------------- robustness ----------------
rob = {"No holidays": ("ly ~ rainy + C(wd) + C(week)", d[d.holiday == 0]),
       "Workdays only": ("ly ~ rainy + C(wd) + C(week)", d[d.workday == 1]),
       "Mar-Jun (before TPASS)": (F2, d[d.date < "2023-07-01"]),
       "Jul-Dec (after TPASS)": (F2, d[d.date >= "2023-07-01"]),
       "Controlling for temperature": ("ly ~ rainy + temp_c + I(temp_c**2) + C(wd) + holiday + C(week)", d),
       "Without 4 Dec (extreme low day)": (F2, d[d.date != "2023-12-04"])}
R["rob"] = {}
for k, (f, dd) in rob.items():
    m = smf.ols(f, dd).fit(cov_type="HC2"); R["rob"][k] = dict(pct=pct(m.params.rainy), p=m.pvalues.rainy, n=int(m.nobs))
mc = smf.ols("ly ~ I(precip_mm/10) + C(wd) + holiday + C(week)", d).fit(cov_type="HC2")
R["rob"]["Per 10 mm of rain"] = dict(pct=pct(mc.params["I(precip_mm / 10)"]), p=mc.pvalues["I(precip_mm / 10)"], n=int(mc.nobs))

# ---------------- Fig 1: daily series ----------------
fig, ax = plt.subplots(figsize=(6.8, 2.7))
for dt in daily.date[daily.rainy == 1]:
    ax.axvspan(dt - pd.Timedelta(hours=12), dt + pd.Timedelta(hours=12), color=BLUE, alpha=.5, lw=0)
ax.plot(daily.date, daily.trips, color=NAVY, lw=1)
ty = daily[daily.date.isin(typhoon)]; ax.scatter(ty.date, ty.trips, marker="x", color=RED, s=18, zorder=3, label="Typhoon day (excluded)"); ax.legend(frameon=False, fontsize=7, loc="lower left")
ax.axvline(pd.Timestamp("2023-07-01"), color=RED, ls="--", lw=1)
ax.text(pd.Timestamp("2023-07-04"), daily.trips.max() * .98, "TPASS launch", color=RED, fontsize=8, va="top")
ax.set_ylabel("Transfer trips per day"); ax.set_ylim(0, None)
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"{x/1000:.0f}k"))
ax.set_title("Daily transfer trips (blue bands = rainy days, 1 mm or more)", fontsize=9, loc="left")
fig.tight_layout(); fig.savefig("data/derived/draft_fig2_daily_rides.png", dpi=200); plt.close()

# ---------------- station panel ----------------
sd = pd.read_csv("data/derived/trips_station_day.csv", parse_dates=["date"])
tot = sd.groupby("station").trips.sum()
P = (sd[sd.station.isin(tot[tot >= 1000].index)]
     .pivot_table(index="date", columns="station", values="trips", aggfunc="sum").reindex(d.date).fillna(0))
active = P.columns[(P[P.index < "2023-04-01"].sum() > 0) & (P[P.index >= "2023-12-01"].sum() > 0)]
P = P[active]; hub = P.columns.str.contains("捷運").astype(int)
R.update(n_stations=int(P.shape[1]), n_hub=int(hub.sum()))
Y = np.log(P.values + 1); rv = d.rainy.values.astype(float)
X = np.outer(rv, hub)
dm = lambda A: A - A.mean(0, keepdims=True) - A.mean(1, keepdims=True) + A.mean()
Yd, Xd = dm(Y), dm(X); b = (Xd * Yd).sum() / (Xd ** 2).sum()
g = (Xd * (Yd - b * Xd)).sum(1); se = np.sqrt((g ** 2).sum()) / (Xd ** 2).sum()
R["hub_interaction"] = dict(pts=100 * b, se_pts=100 * se, t=b / se)
# per-station effect, same calendar design for every station
Xs = pd.get_dummies(d[["wd", "week"]].astype(str), drop_first=True).astype(float)
Xs.insert(0, "holiday", d.holiday.values); Xs.insert(0, "rainy", rv); Xs.insert(0, "const", 1.0)
B = np.linalg.lstsq(Xs.values, Y, rcond=None)[0]
st = pd.DataFrame({"station": P.columns, "hub": hub, "pct": pct(B[1]), "trips": P.sum().values.astype(int)})
st.to_csv("data/derived/station_effects.csv", index=False)
R.update(med_hub=float(st.pct[st.hub == 1].median()), med_other=float(st.pct[st.hub == 0].median()))
top = st.sort_values("trips", ascending=False).head(15).sort_values("pct")
R["top15"] = top[["station", "pct", "trips"]].round(1).values.tolist()
big = st[st.trips >= 5000]
R["most_hit"] = big.nsmallest(5, "pct")[["station", "pct", "trips"]].round(1).values.tolist()
R["least_hit"] = big.nlargest(5, "pct")[["station", "pct", "trips"]].round(1).values.tolist()

fig, ax = plt.subplots(figsize=(6.8, 2.5)); bins = np.linspace(-70, 30, 51)
ax.hist(st.pct[st.hub == 0], bins, color=GREY, label=f"Other stations (median {R['med_other']:.0f}%)")
ax.hist(st.pct[st.hub == 1], bins, color=NAVY, alpha=.85, label=f"MRT exit stations (median {R['med_hub']:.0f}%)")
ax.axvline(0, color="k", lw=.8); ax.set_xlabel("Change in trips on rainy days (%)"); ax.set_ylabel("Stations")
ax.legend(frameon=False); fig.tight_layout(); fig.savefig("data/derived/draft_fig5_mrt_vs_other.png", dpi=200); plt.close()

sel = pd.concat([big.nsmallest(10, "pct"), big.nlargest(10, "pct")]).sort_values("pct")
fig, ax = plt.subplots(figsize=(6.8, 4.2))
ax.barh(range(len(sel)), sel.pct, color=[RED if v < st.pct.median() else NAVY for v in sel.pct])
for y, v in enumerate(sel.pct): ax.text(v + .5, y, f"{v:.0f}%", va="center", ha="left", fontsize=7, color="white" if v < -6 else "k")
ax.set_yticks(range(len(sel))); ax.set_yticklabels([s.replace("_1", "") for s in sel.station], fontproperties=CJK)
ax.axvline(st.pct.median(), color="k", ls=":", lw=.8); ax.text(st.pct.median() - .5, len(sel) - .4, f"median {st.pct.median():.0f}%", fontsize=7, ha="right")
ax.set_xlabel("Change in trips on rainy days (%)"); ax.set_xlim(-55, 0)
ax.set_title("10 most and 10 least affected stations (stations with 5,000+ trips)", fontsize=9, loc="left")
fig.tight_layout(); fig.savefig("data/derived/draft_fig4_most_least_affected.png", dpi=200); plt.close()

# ---------------- hourly ----------------
h = pd.read_csv("data/derived/trips_hourly.csv", parse_dates=["date"])
H = h.pivot_table(index="date", columns="hour", values="trips", aggfunc="sum").reindex(index=d.date, columns=range(24)).fillna(0)
def hour_eff(mask):
    dd = d[mask]; Xh = pd.get_dummies(dd[["wd", "week"]].astype(str), drop_first=True).astype(float)
    Xh.insert(0, "rainy", dd.rainy.values.astype(float)); Xh.insert(0, "const", 1.0)
    return pct(np.linalg.lstsq(Xh.values, np.log(H.values[mask.values] + 1), rcond=None)[0][1])
hw, he = hour_eff(d.workday == 1), hour_eff(d.workday == 0)
R["hour_work"] = {int(k): round(float(v), 1) for k, v in enumerate(hw)}
R["hour_off"] = {int(k): round(float(v), 1) for k, v in enumerate(he)}
hrs = list(range(6, 24)); M = np.vstack([hw[6:], he[6:]])
fig, ax = plt.subplots(figsize=(6.8, 1.9))
im = ax.imshow(M, cmap="Reds_r", vmin=-40, vmax=0, aspect="auto")
ax.set_yticks([0, 1]); ax.set_yticklabels(["Workdays", "Weekends/holidays"])
ax.set_xticks(range(len(hrs))); ax.set_xticklabels(hrs); ax.set_xlabel("Hour of day")
for i in range(2):
    for j in range(len(hrs)): ax.text(j, i, f"{M[i, j]:.0f}", ha="center", va="center", fontsize=6.5, color="white" if M[i, j] < -27 else "k")
fig.colorbar(im, ax=ax, label="% change", fraction=.03); fig.tight_layout(); fig.savefig("data/derived/draft_fig6_hours.png", dpi=200); plt.close()

json.dump(R, open("data/derived/results.json", "w"), indent=1, ensure_ascii=False, default=float)
print(json.dumps(R, indent=1, ensure_ascii=False, default=float))
