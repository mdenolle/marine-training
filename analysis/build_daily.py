"""Build one daily table of training and recovery, compute the statistics,
and write analysis/daily.js for analysis.html.

Inputs (git-ignored, refreshed from Garmin Connect):
  data/garmin_runs_*.csv      one row per run
  data/nightly_recovery.csv   one row per night: sleep_h, rhr, hrv
  data/vo2max_weekly.csv      Garmin running VO2max, one value per week
Run:  ~/anaconda3/bin/python analysis/build_daily.py
"""
import glob, json, re
import numpy as np
import pandas as pd

runs = pd.read_csv(sorted(glob.glob("data/garmin_runs_*.csv"))[-1], parse_dates=["start_time"])
runs["date"] = runs.start_time.dt.normalize()
day = runs.groupby("date").agg(run_km=("distance_km", "sum"), run_min=("duration_min", "sum"))

# End the axis at today, not at a date frozen in the source. A hard-coded 2026-12-20 here
# left the published analysis page showing stale data for ten days. Note that nothing runs
# this script automatically: run_daily_check.sh only runs plan/readiness.py.
idx = pd.date_range("2025-06-20", pd.Timestamp.today().normalize(), freq="D")
d = day.reindex(idx).fillna(0.0)
d["run_km_7d"] = d.run_km.rolling(7, min_periods=1).sum()
d["acwr"] = d.run_min.rolling(7).sum() / (d.run_min.rolling(28).sum() / 4)  # acute:chronic load

# Build the nightly recovery table from the two files the launch agent keeps up to date.
# It used to be read from data/nightly_recovery.csv, which nothing refreshed, so the recovery
# series on the published page stopped at the last night anyone had added by hand.
_sn = pd.read_csv("data/sleep_nightly.csv", parse_dates=["date"]).set_index("date")
_rh = pd.read_csv("data/rhr_daily.csv", parse_dates=["date"]).set_index("date").rhr
n = pd.DataFrame({"sleep_h": _sn.sleep_h, "rhr": _rh, "hrv": _sn.hrv}).dropna()
n["run_min_d-1"] = d.run_min.shift(1)
n["run_min_7d"] = d.run_min.shift(1).rolling(7, min_periods=1).sum()
n["run_min_wk_28d"] = d.run_min.shift(1).rolling(28, min_periods=1).sum() / 4
n.to_csv("data/nightly_recovery.csv", index_label="date")   # analysis/build_headlines.py reads this
d = d.join(n[["sleep_h", "rhr", "hrv"]])

# Skiing: uphill, downhill and flat touring in one series. Hours is the only quantity that
# compares across the three, and it is what plan.js budgets cross-training in (cross_h).
ski = pd.read_csv("data/ski_activities.csv", parse_dates=["date"])
sk = ski.groupby("date").agg(ski_h=("minutes", lambda x: x.sum() / 60),
                             ski_km=("km", "sum"), ski_vert=("gain_m", "sum"))
d = d.join(sk).fillna({"ski_h": 0.0, "ski_km": 0.0, "ski_vert": 0.0})

vo = pd.read_csv("data/vo2max_weekly.csv", parse_dates=["week_start"]).set_index("week_start").vo2max
d["vo2max"] = vo.reindex(idx).ffill()

# Statistics on nights with recovery data; load predictors lagged to the day before the night
s = d.copy()
s["run_min_d1"] = s.run_min.shift(1)
s["run_min_7d"] = s.run_min.shift(1).rolling(7, min_periods=1).sum()
s = s.dropna(subset=["sleep_h", "rhr", "hrv"])
cols = ["sleep_h", "rhr", "hrv", "run_min_d1", "run_min_7d"]
corr = s[cols].corr().round(2)

def ols(y, xs):
    z = (s[[y] + xs] - s[[y] + xs].mean()) / s[[y] + xs].std()
    A = np.column_stack([np.ones(len(z))] + [z[x] for x in xs]); yy = z[y].values
    b = np.linalg.lstsq(A, yy, rcond=None)[0]; e = yy - A @ b
    se = np.sqrt(np.diag(e @ e / (len(yy) - A.shape[1]) * np.linalg.inv(A.T @ A)))
    r2 = 1 - e @ e / ((yy - yy.mean()) @ (yy - yy.mean()))
    return {"y": y, "r2": round(r2, 2), "terms": [[x, round(bb, 2), round(bb / ss, 1)] for x, bb, ss in zip(xs, b[1:], se[1:])]}

stats = {"n": int(len(s)), "from": str(s.index.min().date()), "to": str(s.index.max().date()),
         "corr": {"cols": cols, "m": corr.values.tolist()},
         "ols": [ols("rhr", ["sleep_h", "run_min_d1", "run_min_7d"]), ols("hrv", ["sleep_h", "run_min_d1", "run_min_7d"])]}

# ---- Run performance against the night before ----
r = runs.copy()
r["pace"] = r.duration_min / r.distance_km                      # min/km (watch distance)
r["m_per_beat"] = r.distance_km * 1000 / (r.duration_min * r.avg_hr_bpm)  # metres per heartbeat
r["climb_m_per_km"] = r.elev_gain_m / r.distance_km
races = ["2025-11-30", "2026-06-13", "2026-10-04", "2026-11-29"]
r = r[~r.date.dt.strftime("%Y-%m-%d").isin(races)]
r = r[(r.distance_km >= 5) & (r.distance_km <= 25) & (r.climb_m_per_km < 25)]   # road runs, no trail days
r = r.join(n[["sleep_h", "rhr", "hrv"]], on="date").join(d[["vo2max"]], on="date")
r["run_min_7d"] = [d.run_min.loc[x - pd.Timedelta(days=7): x - pd.Timedelta(days=1)].sum() for x in r.date]
rr = r.dropna(subset=["sleep_h", "avg_hr_bpm"])
pcols = ["sleep_h", "rhr", "hrv", "run_min_7d", "pace", "avg_hr_bpm", "m_per_beat"]
pcorr = rr[pcols].corr().round(2)
stats["perf"] = {"n": int(len(rr)), "corr": {"cols": pcols, "m": pcorr.values.tolist()}}

# 18 months: monthly running economy against VO2max
m = r.dropna(subset=["avg_hr_bpm"]).set_index("date").resample("MS").agg({"m_per_beat": "median", "pace": "median", "avg_hr_bpm": "median", "vo2max": "mean", "distance_km": "count"})
m = m[m.distance_km >= 4]
stats["monthly"] = [[str(i.date())[:7], round(a, 3), round(b, 2), round(c), round(v, 1), int(k)] for i, (a, b, c, v, k) in m.iterrows()]
stats["econ_vs_vo2_r"] = round(m.m_per_beat.corr(m.vo2max), 2)

# Short vs normal nights: next-day run
sn = rr[rr.sleep_h < 6.5]; ok = rr[rr.sleep_h >= 6.5]
stats["short_nights"] = {"n_short": int(len(sn)), "n_ok": int(len(ok)),
    "hr": [round(sn.avg_hr_bpm.mean(), 1), round(ok.avg_hr_bpm.mean(), 1)],
    "mpb": [round(sn.m_per_beat.mean(), 3), round(ok.m_per_beat.mean(), 3)],
    "pace": [round(sn.pace.mean(), 2), round(ok.pace.mean(), 2)]}

# Marathon halves from watch mile laps
sp = pd.read_csv("data/marathon_mile_splits.csv")
halves = []
for _, x in sp.iterrows():
    miles = [int(v) for v in x.mile_seconds.split()]
    first = sum(miles[:13]) / 13; second = sum(miles[13:]) / 13
    halves.append({"race": x.race, "date": x.date, "time": x.official_time,
                   "first_min_mile": round(first / 60, 2), "second_min_mile": round(second / 60, 2),
                   "fade_pct": round(100 * (second - first) / first, 1),
                   "slowest": round(max(miles) / 60, 2), "miles": miles})
stats["halves"] = halves
r.to_csv("data/runs_with_recovery.csv", index=False)

rd = r.dropna(subset=["avg_hr_bpm"]).groupby("date").agg(run_hr=("avg_hr_bpm", "mean"), m_per_beat=("m_per_beat", "mean"), pace=("pace", "mean"))
d = d.join(rd)

def col(c, nd=1):
    # + 0.0 turns the -0.0 that rolling-sum residue leaves on zero-run days into 0.0
    return [None if pd.isna(v) else round(float(v), nd) + 0.0 for v in d[c]]

out = {"start": str(idx[0].date()), "series": {c: col(c, 2 if c in ("acwr", "pace", "m_per_beat") else 1) for c in
       ["run_km", "run_km_7d", "acwr", "pace", "run_hr", "m_per_beat", "sleep_h", "rhr", "hrv", "vo2max",
        "ski_h", "ski_km", "ski_vert"]}, "stats": stats}
d.to_csv("data/daily.csv", index_label="date")
open("analysis/daily.js", "w").write("const DAILY=" + json.dumps(out, separators=(",", ":")) + ";\n")
print(len(d), "days;", stats["n"], "nights with recovery data", stats["from"], "to", stats["to"])
print(corr)
for o in stats["ols"]: print(o)
print("runs with night data:", stats["perf"]["n"]); print(pcorr)
print("monthly econ vs vo2 r =", stats["econ_vs_vo2_r"]); print(stats["monthly"])
print(stats["short_nights"])
for h in stats["halves"]: print({k:v for k,v in h.items() if k!="miles"})
