"""What precedes a bad night? Reads the git-ignored data/sleep_acts_2026.json (Garmin nights and
activities) and data/trips.csv (from,to,utc_offset,kind). Prints tables only; writes nothing public.
A night dated D ends on the morning of D, so it follows the activities of day D-1."""
import json, csv, datetime as dt, collections
import numpy as np
J = json.load(open("data/sleep_acts_2026.json"))
trips = list(csv.DictReader(open("data/trips.csv")))
day = dt.timedelta(days=1)
iso = dt.date.fromisoformat

def home_offset(d):
    return -7 if dt.date(2026, 3, 8) <= d < dt.date(2026, 11, 1) or d == dt.date(2026, 11, 1) else -8

acts = collections.defaultdict(list)
for a in J["acts"].values():
    acts[iso(a["start_time"][:10])].append(a)

R = []
for k, n in sorted(J["nights"].items()):
    if not n.get("sleep_hours"): continue
    d = iso(k); off = home_offset(d); kind = "home"
    for t in trips:
        if iso(t["from"]) <= d <= iso(t["to"]): off, kind = float(t["utc_offset"]), t["kind"]
    loc = lambda ms: (dt.datetime(1970, 1, 1) + dt.timedelta(milliseconds=ms, hours=off))
    s, w = loc(n["sleep_start"]), loc(n["sleep_end"])
    mid = dt.datetime.combine(d, dt.time())
    y = acts.get(d - day, [])
    runs = [a for a in y if "running" in a["type"]]
    hard = [a for a in y if a["type"] not in ("pilates", "breathwork") and a["duration_seconds"] > 900]
    end = max([dt.datetime.fromisoformat(a["start_time"]) + dt.timedelta(seconds=a["duration_seconds"]) for a in hard], default=None)
    R.append(dict(d=d, score=n["sleep_score"], h=n["sleep_hours"], bed=(s - mid).total_seconds() / 3600, wake=(w - mid).total_seconds() / 3600,
        awake=n["awake_seconds"] / 60, stress=n["avg_sleep_stress"], rhr=n["resting_heart_rate_bpm"], rem=n["rem_sleep_seconds"] / 60,
        kind=kind, off=off, run_min=sum(a["duration_seconds"] for a in runs) / 60,
        gap=None if end is None else (s - end).total_seconds() / 3600, any=bool(hard),
        late=None if end is None else end.hour + end.minute / 60 >= 16, wkend=(d - day).weekday() in (4, 5)))
B = {r["d"]: r for r in R}
rng = np.random.default_rng(0)
def cmp(name, A, C, key="score"):
    a, c = np.array([r[key] for r in A], float), np.array([r[key] for r in C], float)
    bs = [rng.choice(a, len(a)).mean() - rng.choice(c, len(c)).mean() for _ in range(8000)]
    return f"{a.mean():6.1f} (n={len(a):3d}) vs {c.mean():6.1f} (n={len(c):3d})  diff {a.mean()-c.mean():+5.1f} [{np.percentile(bs,2.5):+5.1f},{np.percentile(bs,97.5):+5.1f}]"

if __name__ == "__main__":
    print(len(R), "nights", R[0]["d"], R[-1]["d"], collections.Counter(r["kind"] for r in R), "bad (<65):", sum(r["score"] < 65 for r in R))
    H = [r for r in R if r["kind"] == "home"]
    prev = lambda r: B.get(r["d"] - day)
    T = {
     "in transit or pre-flight": ([r for r in R if r["kind"] == "transit"], H),
     "abroad / other time zone": ([r for r in R if r["kind"] == "away_tz"], H),
     "first 3 nights back": ([r for r in R if r["kind"] == "back"], H),
     "away, same time zone": ([r for r in R if r["kind"] == "away"], H),
     "home: bed after 22:30": ([r for r in H if r["bed"] > -1.5], [r for r in H if r["bed"] <= -1.5]),
     "home: Fri or Sat night": ([r for r in H if r["wkend"]], [r for r in H if not r["wkend"]]),
     "home: exercise ended after 16:00": ([r for r in H if r["late"]], [r for r in H if r["late"] is False]),
     "home: exercise day vs none": ([r for r in H if r["any"]], [r for r in H if not r["any"]]),
     "home: run >= 100 min": ([r for r in H if r["run_min"] >= 100], [r for r in H if r["run_min"] < 100]),
     "home: night before < 6.5 h": ([r for r in H if prev(r) and prev(r)["h"] < 6.5], [r for r in H if prev(r) and prev(r)["h"] >= 6.5]),
    }
    for key in ("score", "h", "stress", "rem"):
        print("\n==", key)
        for k, (a, c) in T.items(): print(f"{k:34s}", cmp(k, a, c, key) if len(a) > 1 else len(a))
    X = np.array([[1, r["bed"] + 2, r["wkend"], bool(r["late"]), r["run_min"] / 60, prev(r)["h"] - 7.3] for r in H if prev(r)], float)
    names = ["const", "bed 1 h later", "Fri/Sat night", "late exercise", "run, per hour", "prev night +1 h"]
    for key in ("score", "h", "stress"):
        yv = np.array([r[key] for r in H if prev(r)], float)
        b, *_ = np.linalg.lstsq(X, yv, rcond=None); e = yv - X @ b; q = np.linalg.inv(X.T @ X)
        se = np.sqrt(np.diag(q @ (X.T * e**2) @ X @ q) * len(yv) / (len(yv) - X.shape[1]))
        print("\nOLS", key, "n", len(yv), "R2 %.2f" % (1 - e.var() / yv.var()))
        for nm, bi, si in zip(names, b, se): print(f"  {nm:18s}{bi:+6.2f} +/- {1.96*si:.2f}")
    sc = np.array([r["score"] for r in R], float)
    M = np.column_stack([np.ones(len(R))] + [[r[k] for r in R] for k in ("h", "stress", "awake", "rem")])
    for cols, nm in (((0, 1), "hours"), ((0, 1, 2), "+stress"), ((0, 1, 2, 3, 4), "+awake,REM")):
        m = M[:, cols]; b = np.linalg.lstsq(m, sc, rcond=None)[0]; print("score R2", nm, "%.2f" % (1 - (sc - m @ b).var() / sc.var()), b.round(2))
    print("\nBad nights")
    for r in R:
        if r["score"] < 65: print(r["d"], (r["d"] - day).strftime("%a"), r["score"], f"{r['h']:.1f}h bed {(r['bed']%24):.1f} wake {r['wake']:.1f} awake {r['awake']:.0f} stress {r['stress']:.0f} rem {r['rem']:.0f}", r["kind"], f"run {r['run_min']:.0f} min", "late ex" if r["late"] else "", "prev %.1f" % prev(r)["h"] if prev(r) else "")
