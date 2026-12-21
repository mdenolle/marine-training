"""Strongest predictor relationships, as scatter data for training.html.
Picks, from all pairs tested, the strongest positive and negative links that matter for training.
Inputs (git-ignored): data/runs_model.csv (from analysis/hr_model.py), data/sleep_nightly.csv, data/nightly_recovery.csv
Output: analysis/headlines.js
Run:  ~/anaconda3/bin/python analysis/build_headlines.py
"""
import json
import numpy as np, pandas as pd
MI = 1.609344
runs = pd.read_csv("data/runs_model.csv", parse_dates=["day"]).dropna(subset=["pace", "climb", "avg_hr_bpm"])
sleep = pd.read_csv("data/sleep_nightly.csv", parse_dates=["date"])
rec = pd.read_csv("data/nightly_recovery.csv", parse_dates=["date"]).dropna(subset=["sleep_h", "rhr"])

X = np.column_stack([np.ones(len(runs)), runs.pace, runs.climb])
b = np.linalg.lstsq(X, runs.avg_hr_bpm, rcond=None)[0]
runs["hr_adj"] = runs.avg_hr_bpm - b[2] * (runs.climb - runs.climb.mean())        # HR at average climb
runs["hr_resid"] = runs.avg_hr_bpm - X @ b
m = runs.drop(columns=["score"], errors="ignore").merge(sleep[["date", "score"]], left_on="day", right_on="date")

def panel(x, y, xl, yl, title, take, fmt_x=None):
    x, y = np.asarray(x, float), np.asarray(y, float); ok = ~(np.isnan(x) | np.isnan(y)); x, y = x[ok], y[ok]
    r = np.corrcoef(x, y)[0, 1]; s, i = np.polyfit(x, y, 1)
    return {"title": title, "xl": xl, "yl": yl, "r": round(r, 2), "n": int(len(x)), "take": take,
            "pts": [[round(a, 2), round(c, 1)] for a, c in zip(x, y)], "fit": [round(s, 4), round(i, 2)], "mi": fmt_x == "pace"}

P = [
 panel(runs.pace * MI, runs.hr_adj, "pace (min/mile)", "average HR (bpm)", "Pace sets heart rate",
       f"Every minute per mile slower lowers heart rate by about {-b[1] / MI:.0f} bpm. Pace and hills explain most of my run heart rate.", "pace"),
 panel(m.score, m.hr_resid, "sleep score the night before", "HR vs expected for pace and hills (bpm)", "Bad sleep, higher heart rate",
       "A 20-point worse sleep score goes with about 8 bpm more at the same pace. The one health measure that helps predict a run."),
 panel(rec.sleep_h, rec.rhr, "hours slept", "resting HR next morning (bpm)", "Short nights raise resting heart rate",
       "About 1 bpm higher per hour of sleep lost. Resting HR up 4+ bpm turns a hard day easy."),
 panel(sleep.sleep_h, sleep.score, "hours slept", "Garmin sleep score", "Hours drive the sleep score",
       f"About {np.polyfit(sleep.sleep_h, sleep.score, 1)[0]:.0f} points per hour. I wake near 5:15 whatever happens, so bedtime sets the hours."),
]
open("analysis/headlines.js", "w").write("const HEAD=" + json.dumps(P, separators=(",", ":")) + ";\n")
for p in P: print(p["title"], p["r"], p["n"])
