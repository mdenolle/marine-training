"""Daily readiness check: compare last night with my normal, adjust today's session.

Inputs
  data/sleep_nightly.csv   one row per night (append last night first; see plan/daily_check.md)
  data/rhr_daily.csv       date,rhr  (resting heart rate per day, from Garmin)
  plan/plan.js             the plan from plan/build_plan.py
Outputs
  plan/today.js            read by training.html ("Today" box)
  data/readiness_log.csv   one row per day (git-ignored)
  stdout                   JSON: what to do on the Garmin calendar today
Rules (from the analysis; edit here, not in the prompt):
  poor night = sleep score < 60, or sleep < 6 h, or resting HR >= 4 bpm above 14-day median
  one poor night  -> today's hard session becomes an easy run; long run kept, shortened 20%
  two in a row    -> also cut the rest of the week's easy runs by 10%
  no sleep data   -> no change, but say so
Run:  ~/anaconda3/bin/python plan/readiness.py [YYYY-MM-DD]
"""
import json, os, sys
from datetime import date, timedelta
import pandas as pd

TODAY = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date.today()
SCORE_MIN, SLEEP_MIN, RHR_UP = 60, 6.0, 4

P = json.loads(open("plan/plan.js").read()[len("const PLAN_OUT="):-2])
start = date.fromisoformat(P["start"])
wk = (TODAY - start).days // 7 + 1
dow = TODAY.strftime("%a")
week = next((w for w in P["weeks"] if w["w"] == wk), None)
easy = f"easy run, heart rate under {P['easy_hr']} bpm"
if week is None:
    planned, hard = "outside the plan", False
elif week["note"] and week["w"] == 1:
    planned, hard = week["note"], False
else:
    planned = {"Mon": easy, "Tue": f"{week['tue']} (plus easy running)", "Wed": "rest",
               "Thu": week["thu"], "Fri": easy, "Sat": week["sat"], "Sun": "ski or rest"}[dow]
    planned = week.get("fri", planned) if dow == "Fri" else planned
    if "long_day" in week: planned = week[dow.lower()] + (f", {week['long_mi']:g} mi" if dow == week["long_day"] else "")
    session = {"Tue": week["tue"], "Thu": week["thu"], "Sat": week["sat"]}.get(dow, "")
    hard = bool(session) and not session.startswith(("—", "ski", "easy", "strides", "RACE")) and "km easy" not in session
    if week.get("long_day", "Sat") == dow and "long_day" in week: hard = True

def night(d):
    s = pd.read_csv("data/sleep_nightly.csv").set_index("date") if os.path.exists("data/sleep_nightly.csv") else pd.DataFrame()
    return s.loc[str(d)] if str(d) in s.index else None

def rhr_info(d):
    if not os.path.exists("data/rhr_daily.csv"): return None, None
    r = pd.read_csv("data/rhr_daily.csv", parse_dates=["date"]).set_index("date").rhr.dropna()
    today = r.get(pd.Timestamp(d))
    base = r[(r.index < pd.Timestamp(d)) & (r.index >= pd.Timestamp(d) - pd.Timedelta(days=14))]
    if len(base) < 5: base = r[r.index < pd.Timestamp(d)].tail(14)          # fall back to the last 14 readings
    return today, (base.median() if len(base) >= 5 else None)

def poor(d):
    n = night(d); rhr, base = rhr_info(d); why = []
    if n is not None:
        if pd.notna(n.get("score")) and n["score"] < SCORE_MIN: why.append(f"sleep score {int(n['score'])}")
        if pd.notna(n.get("sleep_h")) and n["sleep_h"] < SLEEP_MIN: why.append(f"{n['sleep_h']:.1f} h sleep")
    if rhr is not None and base is not None and rhr - base >= RHR_UP:
        why.append(f"resting HR {rhr:.0f} vs normal {base:.0f}")
    return (n is not None or rhr is not None), why

have, why = poor(TODAY)
_, why_prev = poor(TODAY - timedelta(days=1))
n = night(TODAY); rhr, base = rhr_info(TODAY)

action, adjusted, status = "none", planned, "normal"
if not have:
    status, reason = "no data", "No sleep or resting heart rate from the watch last night, so the plan stands. Wear it tonight."
elif why:
    status = "two poor nights" if why_prev else "poor night"
    reason = "Poor night: " + ", ".join(why) + "."
    if hard and dow == week.get("long_day", "Sat"):
        adjusted = f"long run at easy effort only, about {round(week['long_mi'] * 0.8 * 2) / 2:g} mi, no marathon-pace finish"; action = "replace"
    elif hard:
        adjusted = easy + ", 40 to 50 min"; action = "replace"
    if why_prev:
        reason += " Second poor night in a row: cut this week's remaining easy runs by 10%."
else:
    reason = "Recovered: train as planned."

ph = "base" if wk <= 10 else "build" if wk <= 18 else "race" if wk <= 22 else "taper"
pilates = P["pilates"][ph][dow] if "pilates" in P else ""
if week and "pil_day" in week: pilates = week["pil_day"].get(dow, pilates)
if why and pilates and ("lower" in pilates or "barre" in pilates or "full-body" in pilates):
    pilates = "core with band or mobility (poor night: no heavy legs)"
out = {"pilates": pilates, "date": str(TODAY), "week": wk, "day": dow, "status": status, "planned": planned, "today": adjusted,
       "reason": reason, "action": action,
       "night": None if n is None else {k: (None if pd.isna(n[k]) else float(n[k])) for k in ["sleep_h", "score", "deep_h", "rem_h", "hrv"] if k in n},
       "rhr": None if rhr is None else float(rhr), "rhr_normal": None if base is None else float(base)}
open("plan/today.js", "w").write("const TODAY=" + json.dumps(out, separators=(",", ":")) + ";\n")
row = pd.DataFrame([dict({k: v for k, v in out.items() if k not in ("night", "pilates")}, **(out["night"] or {}))])
LOG = "data/readiness_log.csv"   # the agent runs several times a day: keep one row per date, last run wins
if os.path.exists(LOG):
    old = pd.read_csv(LOG)
    row = pd.concat([old[old["date"].astype(str) != str(TODAY)], row], ignore_index=True)
row.to_csv(LOG, index=False)
print(json.dumps(out, indent=1))
