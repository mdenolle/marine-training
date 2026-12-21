"""Sleep <-> run coach, both directions, in miles.

  tomorrow: "I want to run <pace> with <climb> at or under <HR>" -> sleep goal and bedtime tonight
  today:    "I slept <hours>, score <S>"                          -> pace and climb that keep me at <HR>

Models (refit from data every run, see analysis/hr_model.py):
  run HR  = a + b*pace(min/km) + c*climb(m/km) + fitness + k*(sleep score - my mean)
            fitness = my average HR offset over the last 60 days at a given pace and climb
  score   = s0 + s1*hours slept        (68 nights)
  hours   = wake time - bedtime - awake time; wake time is my median
Prediction error is about 8-9 bpm (31 runs with sleep data). Treat the numbers as a guide.

Usage
  python plan/coach.py tomorrow --pace 8:05 --climb 50 --hr 160     # pace min/mile, climb ft/mile
  python plan/coach.py today                                         # uses last night from Garmin data
  python plan/coach.py today --hours 5.5 --hr 152
"""
import argparse, json
import numpy as np, pandas as pd

MI, FT = 1.609344, 3.28084
runs = pd.read_csv("data/runs_model.csv", parse_dates=["day"]).dropna(subset=["pace", "climb", "avg_hr_bpm"])
sleep = pd.read_csv("data/sleep_nightly.csv", parse_dates=["date"])

X = np.column_stack([np.ones(len(runs)), runs.pace, runs.climb])
a, b, c = np.linalg.lstsq(X, runs.avg_hr_bpm, rcond=None)[0]
runs["res"] = runs.avg_hr_bpm - X @ [a, b, c]
recent = runs[runs.day >= runs.day.max() - pd.Timedelta(days=60)]
fitness = recent.res.mean()
m = runs.drop(columns=["score"], errors="ignore").merge(sleep[["date", "score"]], left_on="day", right_on="date").dropna(subset=["score"])
k = np.polyfit(m.score - m.score.mean(), m.res, 1)[0]                 # bpm per score point
score_mean = m.score.mean()
s1, s0 = np.polyfit(sleep.sleep_h, sleep.score, 1)
wake = sleep.wake_h.median(); awake_h = sleep.awake_min.median() / 60
SCORE_MAX = sleep.score.quantile(0.95)

def mi_pace(s):  # "8:05" min/mile -> min/km
    mn, sc = s.split(":"); return (int(mn) + int(sc) / 60) / MI
def fmt(p_km):
    p = p_km * MI; mn = int(p); sc = round((p - mn) * 60 / 5) * 5
    return f"{mn + sc // 60}:{sc % 60:02d}/mi"
def clock(h):
    h %= 24; return f"{int(h):02d}:{int(round(h % 1 * 60)) % 60:02d}"
def hr(p_km, climb_mkm, score):
    return a + b * p_km + c * climb_mkm + fitness + k * (score - score_mean)

ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["tomorrow", "today"])
ap.add_argument("--pace"); ap.add_argument("--climb", type=float, default=0, help="ft per mile")
ap.add_argument("--hr", type=float, default=152); ap.add_argument("--hours", type=float); ap.add_argument("--score", type=float)
A = ap.parse_args()
climb = A.climb / FT / MI                                               # ft/mile -> m/km

if A.mode == "tomorrow":
    p = mi_pace(A.pace)
    need = score_mean + (A.hr - (a + b * p + c * climb + fitness)) / k if k < 0 else None
    print(f"Session: {fmt(p)}, {A.climb:.0f} ft/mile climb, heart rate goal {A.hr:.0f} bpm")
    print(f"  Predicted HR after an average night (score {score_mean:.0f}): {hr(p, climb, score_mean):.0f} bpm")
    if need is None:
        print("  Sleep shows no effect in my data; no sleep goal.")
    elif need <= sleep.score.quantile(0.10):
        print(f"  Any normal night works (score {max(need, 0):.0f}+ needed).")
    elif need > SCORE_MAX:
        print(f"  Even a great night (score {SCORE_MAX:.0f}) predicts {hr(p, climb, SCORE_MAX):.0f} bpm: "
              f"slow to {fmt((A.hr - a - c * climb - fitness - k * (SCORE_MAX - score_mean)) / b)} or cut climbing.")
    else:
        hrs = (need - s0) / s1; bed = wake - hrs - awake_h
        print(f"  Sleep goal: score {need:.0f}+, about {hrs:.1f} h asleep -> lights out by {clock(bed)} "
              f"(I usually wake at {clock(wake)}).")
else:
    if A.score is None and A.hours is None:
        last = sleep.sort_values("date").iloc[-1]; A.score, A.hours = last.score, last.sleep_h
        print(f"Last night on record: {last.date.date()}, {A.hours:.1f} h, score {A.score:.0f}")
    if A.score is None: A.score = s0 + s1 * A.hours
    for label, cl_ft in [("flat", 0), ("rolling, 50 ft/mile", 50), ("hilly, 100 ft/mile", 100)]:
        cl = cl_ft / FT / MI
        p = (A.hr - a - c * cl - fitness - k * (A.score - score_mean)) / b
        print(f"  To stay at {A.hr:.0f} bpm, {label}: about {fmt(p)}")
    d = k * (A.score - score_mean)
    print(f"  Sleep effect vs an average night: {d:+.1f} bpm at the same pace"
          + ("; keep today easy, skip the hard session." if A.score < 60 else "."))
print(f"(error about 8-9 bpm; fitness offset {fitness:+.1f} bpm over 60 days; {k:+.2f} bpm per sleep-score point; score = {s0:.0f} + {s1:.1f} x hours)")
