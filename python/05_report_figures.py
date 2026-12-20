"""Step 5: final report figures (all 7 charts and the station map), with readable text.
Run from the repo root after 02_estimates.py and 03_subgroups.py:  python python/05_report_figures.py"""
import json, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch
import logging; logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
OUT = "data/derived/"; FIG = "figures/"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5, "axes.titlesize": 11.5, "axes.labelsize": 10.5,
                     "xtick.labelsize": 9.5, "ytick.labelsize": 9.5, "legend.fontsize": 9.5,
                     "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 220})
CJK = fm.FontProperties(family=["Noto Sans CJK JP", "Microsoft JhengHei", "PingFang TC", "sans-serif"], size=9)
NAVY, RED, GREY, BLUE, LIGHT = "#1f3b57", "#c0392b", "#bdbdbd", "#9ecae1", "#e8eef5"
R = json.load(open(OUT + "results.json")); H = json.load(open(OUT + "hetero.json"))

# ---------- Fig 1: research framework (two rows, text fits) ----------
steps = [("1. Data", "6.15M rides\n+ daily rain"), ("2. Cleaning", "holidays,\ntyphoon days"),
         ("3. First look", "daily ride\nchart"), ("4. Hypotheses", "from theory and\nearlier studies"),
         ("5. Baseline", "rainy vs dry,\nbootstrap CI"), ("6. Subgroups", "trips, stations,\nhours"),
         ("7. Checks", "robustness,\nactions")]
fig, ax = plt.subplots(figsize=(7.2, 3.3)); ax.axis("off"); ax.set_xlim(0, 4); ax.set_ylim(0, 2)
pos = [(0, 1), (1, 1), (2, 1), (3, 1), (3, 0), (2, 0), (1, 0)]
for i, ((t, sub), (x, y)) in enumerate(zip(steps, pos)):
    dark = i in (4, 5)
    ax.add_patch(FancyBboxPatch((x + .06, y + .12), .88, .76, boxstyle="round,pad=0.02", fc=NAVY if dark else LIGHT, ec=NAVY, lw=1.2))
    ax.text(x + .5, y + .64, t, ha="center", va="center", fontsize=10.5, weight="bold", color="white" if dark else NAVY)
    ax.text(x + .5, y + .34, sub, ha="center", va="center", fontsize=9.5, color="white" if dark else "#333333")
arrow = dict(arrowstyle="-|>", color=NAVY, lw=1.3)
for a, b in [(0, 1), (1, 2), (2, 3)]:
    (x1, y1), (x2, y2) = pos[a], pos[b]; ax.annotate("", xy=(x2 + .06, y2 + .5), xytext=(x1 + .94, y1 + .5), arrowprops=arrow)
for a, b in [(4, 5), (5, 6)]:
    (x1, y1), (x2, y2) = pos[a], pos[b]; ax.annotate("", xy=(x2 + .94, y2 + .5), xytext=(x1 + .06, y1 + .5), arrowprops=arrow)
ax.annotate("", xy=(3.5, .88), xytext=(3.5, 1.12), arrowprops=arrow)
fig.savefig(FIG + "fig1_framework.png", bbox_inches="tight"); plt.close()

# ---------- Fig 2: daily series ----------
rain = pd.read_csv("data/derived/rain.csv", parse_dates=["date"])
daily = pd.read_csv("data/derived/trips_daily.csv", parse_dates=["date"]).merge(rain, on="date")
ty = pd.to_datetime(["2023-08-03", "2023-09-03", "2023-10-04"])
fig, ax = plt.subplots(figsize=(7.2, 3.2))
for dt in daily.date[daily.precip_mm >= 1]:
    ax.axvspan(dt - pd.Timedelta(hours=12), dt + pd.Timedelta(hours=12), color=BLUE, alpha=.55, lw=0)
ax.plot(daily.date, daily.trips, color=NAVY, lw=1.1)
t = daily[daily.date.isin(ty)]; ax.scatter(t.date, t.trips, marker="x", color=RED, s=30, zorder=3, label="Typhoon day (excluded)")
ax.axvline(pd.Timestamp("2023-07-01"), color=RED, ls="--", lw=1.2); ax.text(pd.Timestamp("2023-07-04"), 35500, "TPASS launch", color=RED, fontsize=10)
ax.set_ylabel("Transfer rides per day"); ax.set_ylim(0, 37000)
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"{x/1000:.0f}k"))
ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b"))
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=BLUE, alpha=.55, label="Rainy day (1 mm or more)"), ax.collections[0]], frameon=False, loc="lower left", ncol=2)
fig.tight_layout(); fig.savefig(FIG + "fig2_daily_rides.png"); plt.close()

# ---------- Fig 3: kinds of trips and station weekend share ----------
R2 = H["R2"]; Q = H["R"]["quartiles"]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 3.4), gridspec_kw={"width_ratios": [1.2, 1]})
labs = ["Short\n<10 min", "Medium\n10–30", "Long\n>30 min", "A-to-B", "Round\ntrip"]
keys = ["Short (under 10 min)", "Medium (10-30 min)", "Long (over 30 min)", "A-to-B trips", "Round trips (same station)"]
v = [R2[k]["pct"] for k in keys]
a1.bar(range(5), v, color=["#7fa7c9", "#3f6e99", NAVY, "#7fa7c9", RED], width=.7)
for i, x in enumerate(v): a1.text(i, x - .6, f"{x:.0f}%", ha="center", va="top", fontsize=10.5, color="black", weight="bold")
a1.set_xticks(range(5)); a1.set_xticklabels(labs); a1.axvline(2.5, color="grey", lw=.8, ls=":")
a1.set_ylabel("Change in rides on rainy days (%)"); a1.set_title("(a) By kind of trip", loc="left"); a1.set_ylim(-40, 0)
vq = [float(x[3]) for x in Q]; sh = [float(x[2]) for x in Q]
a2.bar(range(4), vq, color=["#7fa7c9", "#5b8ab3", "#3f6e99", NAVY], width=.7)
for i, x in enumerate(vq): a2.text(i, x - .4, f"{x:.0f}%", ha="center", va="top", fontsize=10.5, color="black", weight="bold")
a2.set_xticks(range(4)); a2.set_xticklabels([f"Q{i+1}\n{s*100:.0f}%" for i, s in enumerate(sh)])
a2.set_ylim(-26, 0); a2.set_title("(b) Stations by weekend share", loc="left")
a2.set_xlabel("Weekend share: commuter → leisure")
fig.tight_layout(); fig.savefig(FIG + "fig3_trip_and_station_types.png"); plt.close()

# ---------- Fig 4: most and least affected stations ----------
st = pd.read_csv(OUT + "station_effects_typed.csv")
big = st[st.trips >= 5000]
sel = pd.concat([big.nsmallest(10, "pct"), big.nlargest(10, "pct")]).sort_values("pct")
fig, ax = plt.subplots(figsize=(7.2, 6.0))
ax.barh(range(len(sel)), sel.pct, color=[RED if v < st.pct.median() else NAVY for v in sel.pct], height=.72)
for y, v in enumerate(sel.pct): ax.text(v + .6, y, f"{v:.0f}%", va="center", ha="left", fontsize=9.5, color="white", weight="bold")
ax.set_yticks(range(len(sel))); ax.set_yticklabels([s.replace("_1", "") for s in sel.station], fontproperties=CJK)
ax.axvline(st.pct.median(), color="k", ls=":", lw=1); ax.text(st.pct.median() - .5, len(sel) - .3, f"median of all stations: {st.pct.median():.0f}%", fontsize=9.5, ha="right")
ax.set_xlabel("Change in rides on rainy days (%)"); ax.set_xlim(-55, 0)
ax.set_title("Red: 10 most affected   Navy: 10 least affected", loc="left")
fig.tight_layout(); fig.savefig(FIG + "fig4_most_least_affected.png"); plt.close()

# ---------- Fig 5: MRT exits vs others ----------
fig, ax = plt.subplots(figsize=(7.2, 3.0)); bins = np.linspace(-60, 20, 41)
ax.hist(st.pct[st.hub == 0], bins, color=GREY, label=f"Other stations (median {st.pct[st.hub==0].median():.0f}%)")
ax.hist(st.pct[st.hub == 1], bins, color=NAVY, alpha=.85, label=f"MRT exit stations (median {st.pct[st.hub==1].median():.0f}%)")
ax.axvline(0, color="k", lw=.8); ax.set_xlabel("Change in rides on rainy days (%)"); ax.set_ylabel("Number of stations")
ax.legend(frameon=False, loc="upper left"); fig.tight_layout(); fig.savefig(FIG + "fig6_mrt_vs_other.png"); plt.close()

# ---------- Fig 6: hours heatmap ----------
hw = np.array([R["hour_work"][str(h)] for h in range(6, 24)]); he = np.array([R["hour_off"][str(h)] for h in range(6, 24)])
M = np.vstack([hw, he]); hrs = list(range(6, 24))
fig, ax = plt.subplots(figsize=(7.2, 2.4))
im = ax.imshow(M, cmap="Reds_r", vmin=-40, vmax=0, aspect="auto")
ax.set_yticks([0, 1]); ax.set_yticklabels(["Workdays", "Weekends /\nholidays"])
ax.set_xticks(range(len(hrs))); ax.set_xticklabels(hrs); ax.set_xlabel("Hour of day (rental time)")
for i in range(2):
    for j in range(len(hrs)): ax.text(j, i, f"{M[i, j]:.0f}", ha="center", va="center", fontsize=9, color="white" if M[i, j] < -27 else "k")
cb = fig.colorbar(im, ax=ax, fraction=.025, pad=.02); cb.set_label("% change")
fig.tight_layout(); fig.savefig(FIG + "fig7_hours.png"); plt.close()

# ---------- Fig 7: map of rain effects by station (same style as the Leadership report map) ----------
from matplotlib.patches import Polygon as Poly
s = pd.read_csv("data/youbike_stations_2024-07-24.csv"); s["key"] = s.sna.str.replace("YouBike2.0_", "", regex=False)
st["key"] = st.station.str.replace(r"_\d+$", "", regex=True)
m = st.merge(s[["key", "latitude", "longitude"]].drop_duplicates("key"), on="key", how="inner")
cats = [("Large drop", "more than 30%", m.pct < -30, "#d23f3f", 70),
        ("Above-average drop", "22% to 30%", (m.pct >= -30) & (m.pct < -22), "#e8a33d", 34),
        ("Near average", "15% to 22%", (m.pct >= -22) & (m.pct < -15), "#b5b5b5", 22),
        ("Small drop", "less than 15%", m.pct >= -15, "#2f6fd1", 34)]
geo = json.load(open("data/taipei_districts.geo.json"))
fig = plt.figure(figsize=(7.4, 5.2), facecolor="#e6e6e6"); ax = fig.add_axes([0.0, 0.0, 0.62, 1.0]); ax.set_facecolor("#e6e6e6")
for ft in geo["features"]:
    gm = ft["geometry"]; polys = gm["coordinates"] if gm["type"] == "MultiPolygon" else [gm["coordinates"]]
    for poly in polys:
        ax.add_patch(Poly(np.array(poly[0]), closed=True, fc="#fafafa", ec="#a8a8a8", lw=1.1, zorder=1))
for name, rng, mask, col, size in sorted(cats, key=lambda c: c[4]):
    d = m[mask]; ax.scatter(d.longitude, d.latitude, s=size, color=col, edgecolor="white", linewidth=.6, zorder=2 + size / 100)
ax.set_xlim(121.45, 121.67); ax.set_ylim(24.955, 25.215); ax.set_aspect(1 / np.cos(np.radians(25.08))); ax.axis("off")
lg = fig.add_axes([0.62, 0.0, 0.38, 1.0]); lg.axis("off"); lg.set_xlim(0, 1); lg.set_ylim(0, 1)
lg.text(0.02, 0.90, "Change in rides on\nrainy days", fontsize=13, va="top", color="#222222")
for i, (name, rng, mask, col, size) in enumerate(cats):
    y = 0.68 - i * 0.15
    lg.scatter([0.10], [y], s=150, color=col, edgecolor="white", linewidth=.8)
    lg.text(0.22, y + .02, f"{name}: {int(mask.sum())}", fontsize=11.5, va="center", color="#222222")
    lg.text(0.22, y - .045, f"({rng})", fontsize=11.5, va="center", color="#222222")
fig.savefig(FIG + "fig5_rain_effect_map.png", facecolor=fig.get_facecolor()); plt.close()
print("figures done; mapped", len(m))
