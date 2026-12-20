"""Step 3: subgroup estimates (trip types, station weekend share), figure 3 and figure 1.
Run after 02_estimates.py, from the repo root: python python/03_subgroups.py"""
import json, numpy as np, pandas as pd, statsmodels.formula.api as smf
pct=lambda b:100*(np.exp(b)-1)
rain=pd.read_csv("data/derived/rain.csv",parse_dates=["date"])
hol=pd.to_datetime(["2023-04-03","2023-04-04","2023-04-05","2023-06-22","2023-06-23","2023-09-29","2023-10-09","2023-10-10"])
mk=pd.to_datetime(["2023-03-25","2023-06-17","2023-09-23"]); ty=pd.to_datetime(["2023-08-03","2023-09-03","2023-10-04"])
d=pd.read_csv("data/derived/trips_daily.csv",parse_dates=["date"]).merge(rain,on="date")
d=d[~d.date.isin(ty)].copy(); d["ly"]=np.log(d.trips); d["rainy"]=(d.precip_mm>=1).astype(int)
d["wd"]=d.date.dt.dayofweek; d["week"]=d.date.dt.isocalendar().week.astype(int); d["month"]=d.date.dt.month
d["holiday"]=d.date.isin(hol).astype(int); d["workday"]=(((d.wd<5)&~d.date.isin(hol))|d.date.isin(mk)).astype(int)
R={}
m=smf.ols("ly ~ rainy + C(month):C(wd) + holiday",d).fit(cov_type="HC2"); R["month_x_weekday"]=dict(pct=pct(m.params.rainy),p=m.pvalues.rainy,n=int(m.nobs))
m=smf.ols("ly ~ rainy*workday + C(wd) + holiday + C(week)",d).fit(cov_type="HC2")
R["offday"]=pct(m.params.rainy); R["workday"]=pct(m.params.rainy+m.params["rainy:workday"]); R["p_diff"]=m.pvalues["rainy:workday"]
# station types
st=pd.read_csv("data/derived/station_effects.csv")
sd=pd.read_csv("data/derived/trips_station_day.csv",parse_dates=["date"])
sd=sd[sd.station.isin(st.station)].merge(d[["date","workday"]],on="date")
ws=sd.groupby("station").apply(lambda g:g.trips[g.workday==0].sum()/g.trips.sum()).rename("off_share")
st=st.merge(ws,left_on="station",right_index=True)
def typ(s):
    if any(k in s for k in ["臺大","台大","師大","科大","大學","校區","學院"]): return "University campus"
    if any(k in s for k in ["碼頭","河濱","疏散門","公園","動物園","綠地","廣場","水門","自行車道","森林"]): return "Leisure / riverside / park"
    if "捷運" in s: return "MRT exit"
    return "Neighbourhood / other"
st["type"]=st.station.map(typ)
g=st.groupby("type").agg(n=("pct","size"),median=("pct","median"),mean=("pct","mean"),trips=("trips","sum")).round(1)
R["types"]=g.reset_index().values.tolist()
st["off_q"]=pd.qcut(st.off_share,4,labels=["Q1 most commuter","Q2","Q3","Q4 most leisure"])
q=st.groupby("off_q").agg(n=("pct","size"),off_share=("off_share","mean"),median=("pct","median")).round(3)
R["quartiles"]=q.reset_index().astype(str).values.tolist()
mm=smf.ols("pct ~ I(off_share*10)",st).fit(cov_type="HC2"); R["slope_per10pp"]=dict(b=mm.params.iloc[1],p=mm.pvalues.iloc[1])
R["corr"]=float(st[["pct","off_share"]].corr().iloc[0,1])
# per-type ride-weighted pooled effect via daily totals by type
st.to_csv("data/derived/station_effects_typed.csv",index=False)
print(json.dumps(R,indent=1,ensure_ascii=False,default=float))
tt=pd.read_csv("data/derived/trips_by_type.csv",parse_dates=["date"]).merge(d[["date","rainy","wd","week","holiday"]],on="date")
R2={}
for col,lab in [("short","Short (under 10 min)"),("medium","Medium (10-30 min)"),("long","Long (over 30 min)"),("a_to_b","A-to-B trips"),("loop","Round trips (same station)")]:
    m=smf.ols(f"np.log({col}) ~ rainy + C(wd) + holiday + C(week)",tt).fit(cov_type="HC2"); R2[lab]=dict(pct=pct(m.params.rainy),p=m.pvalues.rainy,share=float(tt[col].sum()/tt[["short","medium","long"]].sum().sum()))
print(json.dumps(R2,indent=1,default=float))
json.dump({"R":R,"R2":R2},open("data/derived/hetero.json","w"),default=float,ensure_ascii=False)

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":8.5,"axes.spines.top":False,"axes.spines.right":False})
fig,(a1,a2)=plt.subplots(1,2,figsize=(6.9,2.7),gridspec_kw={"width_ratios":[1.15,1]})
labs=["Short\n(<10 min)","Medium\n(10–30 min)","Long\n(>30 min)","A-to-B","Round trip"]
keys=["Short (under 10 min)","Medium (10-30 min)","Long (over 30 min)","A-to-B trips","Round trips (same station)"]
v=[R2[k]["pct"] for k in keys]; cols=["#7fa7c9","#3f6e99","#1f3b57","#7fa7c9","#c0392b"]
a1.bar(range(5),v,color=cols); a1.set_xticks(range(5)); a1.set_xticklabels(labs,fontsize=7.5); a1.axvline(2.5,color="grey",lw=.6,ls=":")
for i,x in enumerate(v): a1.text(i,x-1,f"{x:.0f}%",ha="center",va="top",fontsize=7.5,color="white")
a1.set_ylabel("Change on rainy days (%)"); a1.set_title("(a) By kind of trip",loc="left",fontsize=9); a1.set_ylim(-37,0)
qq=R["quartiles"]; vq=[float(x[3]) for x in qq]; sh=[float(x[2]) for x in qq]
a2.bar(range(4),vq,color=["#7fa7c9","#5b8ab3","#3f6e99","#1f3b57"])
a2.set_xticks(range(4)); a2.set_xticklabels([f"Q{i+1}\n{s*100:.0f}% wknd" for i,s in enumerate(sh)],fontsize=7.5)
for i,x in enumerate(vq): a2.text(i,x-.6,f"{x:.0f}%",ha="center",va="top",fontsize=7.5,color="white")
a2.set_ylim(-25,0); a2.set_title("(b) Stations by weekend share of rides",loc="left",fontsize=9)
a2.set_xlabel("More commuter  →  more leisure",fontsize=7.5)
fig.tight_layout(); fig.savefig("data/derived/draft_fig3_trip_and_station_types.png",dpi=200)

steps=["Data\n6.15M transfer rides\n+ CWA daily rain","Cleaning\ncalendar, holidays,\ntyphoon days","Model-free\nevidence\n(daily chart)","Main model\nrain effect +\nbootstrap CI","Heterogeneity\nstations and\nhours","Robustness\n6 checks","Business\nrecommendations"]
fig,ax=plt.subplots(figsize=(6.8,1.5)); ax.axis("off"); n=len(steps); w=0.125
for i,s in enumerate(steps):
    x=0.01+i*(w+0.016)
    ax.add_patch(FancyBboxPatch((x,0.12),w,0.76,boxstyle="round,pad=0.01",fc="#1f3b57" if i in (3,4) else "#e8eef5",ec="#1f3b57",lw=1))
    ax.text(x+w/2,0.5,s,ha="center",va="center",fontsize=6.3,color="white" if i in (3,4) else "#1f3b57")
    if i<n-1: ax.annotate("",xy=(x+w+0.016,0.5),xytext=(x+w,0.5),arrowprops=dict(arrowstyle="->",color="#1f3b57"))
ax.set_xlim(0,1); ax.set_ylim(0,1); fig.savefig("data/derived/draft_fig1_framework.png",dpi=220,bbox_inches="tight")
