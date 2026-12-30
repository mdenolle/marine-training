"""Append ski activities to data/ski_activities.csv, skipping any already stored.

Usage: python -I plan/append_ski.py --row 'DATE|START|KM|MIN|GAIN|LOSS|STEPS|HR|KCAL|ID|NAME' [--row ...]
Fields are pipe-separated because Garmin activity names may contain commas.
Called by plan/daily_check.md once a day with whatever Garmin reports for that date.
"""
import csv, os, sys

P = "data/ski_activities.csv"
COLS = ["date", "start", "km", "minutes", "gain_m", "loss_m", "steps", "avg_hr",
        "calories", "type", "type_source", "strava_vert_m", "name", "garmin_id"]


def classify(km, gain, steps):
    """Resort days ride lifts, so they log few steps per km. Skinning and skating log many.
    Among those, flat touring has little climb per km. Marked inferred: correct by hand."""
    if km and steps / km < 150: return "downhill"
    if km and gain / km < 25: return "xc"
    return "uphill"


rows = [a for f, a in zip(sys.argv, sys.argv[1:]) if f == "--row"]
if not rows:
    sys.exit("no --row given")

have = set()
if os.path.exists(P):
    have = {r["garmin_id"] for r in csv.DictReader(open(P))}

new = []
for r in rows:
    f = r.split("|")
    if len(f) != 11:
        sys.exit(f"expected 11 pipe-separated fields, got {len(f)}: {r}")
    date, start, km, mins, gain, loss, steps, hr, kcal, gid, name = [x.strip() for x in f]
    if gid in have:
        continue
    km, gain, steps = float(km), float(gain), float(steps)
    new.append({"date": date, "start": start, "km": round(km, 2), "minutes": round(float(mins), 1),
                "gain_m": int(float(gain)), "loss_m": int(float(loss)), "steps": int(steps),
                "avg_hr": hr, "calories": kcal, "type": classify(km, gain, steps),
                "type_source": "inferred", "strava_vert_m": "", "name": name, "garmin_id": gid})
    have.add(gid)

if not new:
    print("no new ski activities")
    sys.exit(0)

fresh = not os.path.exists(P)
with open(P, "a", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=COLS)
    if fresh: w.writeheader()
    w.writerows(new)
print("added", len(new), "ski activities:", ", ".join(f"{r['date']} {r['km']} km" for r in new))
