"""Usage: python -I sleep_row.py <saved_sleep_json> <out_csv>
Appends one row of nightly sleep features (no-op if the night has no sleep)."""
import json, sys, csv, os, statistics as st
from datetime import datetime, timezone
d = json.load(open(sys.argv[1]))
if isinstance(d, dict) and "result" in d and isinstance(d["result"], str): d = json.loads(d["result"])
s = d.get("dailySleepDTO") or {}
if not s.get("sleepTimeSeconds"): sys.exit(0)
loc = lambda ms: datetime.fromtimestamp(ms / 1000, timezone.utc)
bed, wake = loc(s["sleepStartTimestampLocal"]), loc(s["sleepEndTimestampLocal"])
bed_h = bed.hour + bed.minute / 60; bed_h = bed_h - 24 if bed_h >= 12 else bed_h   # hours after midnight, negative = before
vals = lambda k: [x["value"] for x in d.get(k) or [] if x.get("value") is not None]
hrv = vals("hrvData"); hr = vals("sleepHeartRate"); bb = vals("sleepBodyBattery")
row = {"date": s["calendarDate"], "sleep_h": round(s["sleepTimeSeconds"] / 3600, 2),
 "deep_h": round((s.get("deepSleepSeconds") or 0) / 3600, 2), "light_h": round((s.get("lightSleepSeconds") or 0) / 3600, 2),
 "rem_h": round((s.get("remSleepSeconds") or 0) / 3600, 2), "awake_min": round((s.get("awakeSleepSeconds") or 0) / 60),
 "bed_h": round(bed_h, 2), "wake_h": round(wake.hour + wake.minute / 60, 2),
 "score": ((s.get("sleepScores") or {}).get("overall") or {}).get("value"),
 "restless": d.get("restlessMomentsCount"), "awake_count": s.get("awakeCount"),
 "resp": s.get("averageRespirationValue"), "sleep_stress": s.get("avgSleepStress"),
 "sleep_hr": s.get("avgHeartRate"), "min_hr": min(hr) if hr else None,
 "hrv": d.get("avgOvernightHrv"), "hrv_sd": round(st.pstdev(hrv), 1) if len(hrv) > 2 else None,
 "bb_gain": (max(bb) - bb[0]) if bb else None, "bb_wake": bb[-1] if bb else None,
 "sleep_need_min": (s.get("sleepNeed") or {}).get("actual")}
new = not os.path.exists(sys.argv[2])
with open(sys.argv[2], "a", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(row)); 
    if new: w.writeheader()
    w.writerow(row)
print(row["date"], row["sleep_h"], row["score"])
