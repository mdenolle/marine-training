"""Predict average heart rate on a run from pace, run shape, time of day, fitness and sleep.

Inputs (git-ignored): data/garmin_runs_*.csv, data/daily.csv, data/vo2max_weekly.csv,
                      data/sleep_nightly.csv (optional; sleep terms only where it exists)
Model: ordinary least squares, checked by leave-one-out prediction error.
Run:  ~/anaconda3/bin/python analysis/hr_model.py
"""
import glob, json, os
import numpy as np, pandas as pd

runs = pd.read_csv(sorted(glob.glob("data/garmin_runs_*.csv"))[-1], parse_dates=["start_time"])
daily = pd.read_csv("data/daily.csv", parse_dates=["date"]).set_index("date")
vo = pd.read_csv("data/vo2max_weekly.csv", parse_dates=["week_start"]).set_index("week_start").vo2max

r = runs[(runs.distance_km >= 3) & (runs.distance_km <= 25) & runs.avg_hr_bpm.between(100, 200)].copy()
r["pace"] = r.duration_min / r.distance_km                             # min/km
r = r[r.pace.between(4.0, 8.0)]                                        # drop hikes, walks, GPS junk
r["day"] = r.start_time.dt.normalize()
r["hour"] = r.start_time.dt.hour + r.start_time.dt.minute / 60
r["climb"] = r.elev_gain_m / r.distance_km                             # m per km
km = daily.run_km
r["load28"] = [km.loc[d - pd.Timedelta(days=28): d - pd.Timedelta(days=1)].sum() / 4 for d in r.day]
r["load7"] = [km.loc[d - pd.Timedelta(days=7): d - pd.Timedelta(days=1)].sum() for d in r.day]
r["vo2"] = vo.reindex(r.day, method="ffill").values
r["t_days"] = (r.day - r.day.min()).dt.days
r["morning"] = (r.hour < 10).astype(int)

def fit(df, cols, y="avg_hr_bpm"):
    df = df.dropna(subset=cols + [y])
    X = np.column_stack([np.ones(len(df))] + [df[c] for c in cols]); Y = df[y].values
    b, *_ = np.linalg.lstsq(X, Y, rcond=None)
    res = Y - X @ b; n, k = X.shape
    se = np.sqrt(np.diag(res @ res / (n - k) * np.linalg.inv(X.T @ X)))
    H = X @ np.linalg.inv(X.T @ X) @ X.T
    loo = res / (1 - np.diag(H))                                       # leave-one-out residuals
    return {"n": n, "cols": cols, "b": b, "se": se, "r2": 1 - res.var() / Y.var(),
            "rmse_loo": float(np.sqrt((loo ** 2).mean())), "sd_y": float(Y.std()), "df": df}

base = ["pace", "distance_km", "climb"]
M = {"pace and course": fit(r, base),
     "+ time of day": fit(r, base + ["hour"]),
     "+ fitness": fit(r, base + ["hour", "vo2", "load28", "load7", "t_days"])}

sp = "data/sleep_nightly.csv"
if os.path.exists(sp):
    s = pd.read_csv(sp, parse_dates=["date"]).set_index("date")      # date = morning the night ended
    for c in ["sleep_h", "deep_h", "rem_h", "score", "hrv", "sleep_hr", "bb_wake", "bed_h"]:
        r[c] = s[c].reindex(r.day).values
    rs = r.dropna(subset=["sleep_h", "deep_h", "sleep_hr", "bb_wake"])
    if len(rs) < 30:
        print(f"only {len(rs)} runs with sleep data; sleep terms skipped")
    else:
     M["fitness only, sleep nights"] = fit(rs, base + ["hour", "vo2", "load28", "load7", "t_days"])
     M["+ sleep"] = fit(rs, base + ["hour", "vo2", "load28", "load7", "t_days", "sleep_h", "deep_h", "sleep_hr", "bb_wake"])

for name, m in M.items():
    print(f"\n{name}: n={m['n']}  R2={m['r2']:.2f}  LOO error={m['rmse_loo']:.1f} bpm  (HR spread {m['sd_y']:.1f})")
    for c, b, e in zip(["const"] + m["cols"], m["b"], m["se"]):
        print(f"   {c:12s} {b:8.3f}  t={b/e:6.1f}")
r.to_csv("data/runs_model.csv", index=False)
