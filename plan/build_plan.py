"""Build the spring 2027 training plan FROM the analysis.

Order: read the analysis outputs first, derive the numbers the plan needs, then lay
out the weeks. Nothing in the plan is typed by hand except the race, goal, start
date and the two weeks already fixed (plan/constraints.json).

Inputs
  analysis/daily.js        stats from analysis/build_daily.py (run it first)
  data/daily.csv           daily run km (git-ignored)
  plan/constraints.json    race, goal, fixed weeks, Garmin predictions
Outputs
  plan/plan.js                     read by training.html
  training-plan-spring-2027.md     the written plan
Run:  ~/anaconda3/bin/python plan/build_plan.py
"""
import json, re
import pandas as pd

C = json.load(open("plan/constraints.json"))
S = json.loads(open("analysis/daily.js").read()[len("const DAILY="):-2])["stats"]
ADJ = C.get("adjusted_weeks", {})      # one-off changes to a week; later weeks keep their own ramp
daily = pd.read_csv("data/daily.csv", parse_dates=["date"]).set_index("date")


def secs(t):
    p = [int(x) for x in t.split(":")]
    return p[0] * 3600 + p[1] * 60 + p[2] if len(p) == 3 else p[0] * 60 + p[1]


MI = 1.609344
def pace(sec_per_km):                      # shown as min/mile, rounded to 5 s
    t = round(sec_per_km * MI / 5) * 5
    return f"{int(t // 60)}:{int(t % 60):02d}/mi"

def miles(text):                           # every "<n> km" in a string -> miles
    def f(m):
        v = float(m.group(1)) / MI
        return (f"{v:.1f}" if v < 3 else f"{round(v * 2) / 2:g}") + " mi"
    return re.sub(r"(\d+(?:\.\d+)?) km", f, text)


# ---------------- 1. What the analysis says ----------------
races = [h["date"] for h in S["halves"]]
blocks = []
for r in races:
    end = pd.Timestamp(r)
    wk = daily.run_km.loc[end - pd.Timedelta(days=84): end - pd.Timedelta(days=1)].resample("7D").sum()
    blocks.append({"race": r, "avg": wk.mean(), "peak": wk.max(), "gaps": int((wk < 25).sum())})
base_km = sum(b["avg"] for b in blocks) / len(blocks)                       # usual weekly km before a marathon
gap_weeks = sum(b["gaps"] for b in blocks) / len(blocks)

M = S["monthly"]                                                             # [month, m/beat, pace, hr, vo2, n]
recent, year_ago = M[-3:], [m for m in M if "2025-09" <= m[0] <= "2025-11"]
hr_now = round(sum(m[3] for m in recent) / 3)
hr_then = round(sum(m[3] for m in year_ago) / len(year_ago))
easy_pace_now = sum(m[2] for m in recent) / 3 * 60                           # s
economy_gain = sum(m[1] for m in recent) / 3 / (sum(m[1] for m in year_ago) / len(year_ago)) - 1

H = S["halves"]
best = min(H, key=lambda h: h["fade_pct"])
fade_best = best["fade_pct"]

sleep_beta = next(o for o in S["ols"] if o["y"] == "rhr")["terms"][0][1]
load_beta = next(o for o in S["ols"] if o["y"] == "rhr")["terms"][2][1]

P = C["garmin_predictions_2026_12_20"]
goal_s = secs(C["race"]["goal"]); mp = goal_s / 42.195
half_now = secs(P["half"]) / 21.0975; tenk_now = secs(P["10k"]) / 10
pred_mar = secs(P["marathon"])
gap_to_goal = pred_mar - goal_s
# Same ratio that links Garmin's predicted marathon to its half and 10K, applied to the goal
thr_goal = mp * half_now / (pred_mar / 42.195)
int_goal = mp * tenk_now / (pred_mar / 42.195)
half_gate = goal_s * secs(P["half"]) / pred_mar

# ---------------- 2. Volume: derived from the blocks ----------------
GROWTH = 1.35         # final-12-week average vs history; lower because skiing, bike and strength carry part of the aerobic load
target_avg = base_km * GROWTH
peak = round(target_avg * 1.14)
n_weeks = 24
start = pd.Timestamp(C["start"])
down = {4, 8, 14, 18}
ramp_from, ramp_to = 2, 21
first_free = max(int(k) for k in C["fixed_weeks"]) + 1
w0 = round(base_km * 1.05)                                                   # first free week: just above history

km = {}
for w in range(1, n_weeks + 1):
    if str(w) in C["fixed_weeks"]:
        km[w] = C["fixed_weeks"][str(w)]["km"]; continue
    if w <= ramp_to:
        f = (w - first_free) / (ramp_to - first_free)
        v = w0 + f * (peak - w0)
    elif w == 22:
        v = peak * 0.94
    elif w == 23:
        v = peak * 0.75
    else:
        v = peak * 0.40
    if w in down:
        v *= 0.82
    km[w] = round(v)
# keep week-to-week jumps under 10% outside down/recovery weeks
for w in range(first_free + 1, ramp_to + 1):
    prev = km[w - 1] if (w - 1) not in down else km[w - 2]
    if w not in down:
        km[w] = min(km[w], round(prev * 1.10))

for k, a in ADJ.items():
    if "mi" in a: km[int(k)] = round(a["mi"] * MI)

# Long runs: how many runs of 30 km or more each block had (race day excluded), and their length
n30 = []
for r in races:
    end = pd.Timestamp(r)
    seg = daily.run_km.loc[end - pd.Timedelta(days=84): end - pd.Timedelta(days=1)]
    n30.append(int(((seg >= 30) & (seg < 40)).sum()))
N_LONGEST = max(1, round(sum(n30) / len(n30)))
LONG_MAX = round(daily.run_km[(daily.run_km >= 30) & (daily.run_km < 40)].median())
LONGEST_WEEKS = [21, 19, 16][:N_LONGEST + 1]          # one more than history, latest first
def long_run(w):
    if w == 24: return 42.2
    if "long_mi" in ADJ.get(str(w), {}): return round(ADJ[str(w)]["long_mi"] * MI)
    if str(w) in C["fixed_weeks"]: return {1: 0, 2: 16}.get(w, 0)
    if w in LONGEST_WEEKS: return LONG_MAX
    return min(LONG_MAX - 2, max(16, round(km[w] * (0.5 if km[w] < 50 else 0.47))))

# ---------------- 3. Sessions: paces from the analysis ----------------
def phase(w):
    return "Base and ski" if w <= 10 else "Build" if w <= 18 else "Race-specific" if w <= 22 else "Taper"

def blend(now, goal, w):         # move a pace from today's fitness to goal fitness by week 20
    f = min(1, max(0, (w - 3) / 17)); return now + f * (goal - now)

def sessions(w):
    t = pace(blend(half_now, thr_goal, w)); i = pace(blend(tenk_now, int_goal, w)); m = pace(mp)
    L = long_run(w)
    if w == 1: return ("—", "—", "—")
    if w == 24: return ("3 × 1.6 km at " + m, "6 km easy + strides", "RACE")
    if w == 23: return ("4 × 1 km at " + i, "20 min at " + t, f"{round(L*0.65)} km with 8 km at {m}")
    if w in down: return ("strides", f"20 min at {t}", f"{L} km easy")
    if w <= 10:
        q = ["6 × 60 s hill", f"3 × 8 min at {t}", "8 × 60 s hill", f"3 × 10 min at {t}", f"2 × 15 min at {t}"][min(4, (w - 2) // 2)]
        return ("easy + 6 × 20 s strides", q, f"{L} km easy")
    if w == 20: return ("easy", "easy", "HALF MARATHON CHECK")
    mpkm = min(18, 6 + 2 * (w - 11)) if w <= 18 else (16 if w == 21 else 12 if w == 22 else 14)
    reps = ["6 × 800 m", "5 × 1 km", "6 × 1 km", "", "5 × 1.2 km", "4 × 1.6 km", "6 × 1 km", "", "6 × 1 km", "", "5 × 1.6 km", "4 × 1.6 km"][w - 11]
    thr = ["3 × 10 min", "2 × 15 min", "3 × 12 min", "", "3 × 12 min", "2 × 20 min", "3 × 15 min", "", "3 × 15 min", "", "2 × 20 min", "2 × 20 min"][w - 11]
    return (f"{reps} at {i}", f"{thr} at {t}", f"{L} km, last {mpkm} km at {m}")

# Cross-training: skiing in winter, bike and skate later; strength and pilates throughout.
# Hours exclude daily pilates (~3 h/week) and the bike commute (~10 mi/day), which never change.
def cross(w):
    if w == 1:  return ("Tahoe: downhill and uphill skiing most days, gym pilates", "—", "ski", 3, 10)
    if w <= 12: return ("XC ski, skate or bike 45-60 min (replaces the easy run)", "rest or easy XC ski",
                        "ski: XC or skate ~13 mi 2-3 Sundays a month, downhill or uphill the others", 3, 5)
    if w <= 18: return ("bike or skate ski 45 min, or easy run", "rest", "easy bike or ski 60-90 min", 2, 3.5)
    if w <= 22: return ("easy run or bike 45 min", "rest", "easy bike 45-60 min or rest", 2, 2)
    return ("easy run", "rest", "rest" if w == 24 else "easy bike 30-45 min", 1 if w == 23 else 0, 1)

# Daily pilates: Eleni Fit (YouTube), with 15-25 lb dumbbells and resistance bands.
# Chosen by video type around the runs. Heavy legs go on hard-run days (after the run), so easy
# days stay easy; never heavy legs the day before the long run; jumping barre-HIIT only in base.
PILATES = {
 "base":  {"Mon": "standing or full-body, light dumbbells", "Tue": "lower body and glutes, heavy (20-25 lb), after the run",
           "Wed": "core with band: dead bugs, side planks, bridges", "Thu": "lower body or barre (jumps OK), after the run",
           "Fri": "upper body and core, 15 lb", "Sat": "mobility or stretch flow after the long run", "Sun": "upper body and core, or rest if skiing all day"},
 "build": {"Mon": "standing or full-body, light", "Tue": "lower body and glutes, heavy, after the run",
           "Wed": "core with band", "Thu": "upper body and core (legs are working on Tue and Sat)",
           "Fri": "core and hips, no heavy legs", "Sat": "mobility after the long run", "Sun": "lower body, moderate, or full-body"},
 "race":  {"Mon": "mobility", "Tue": "lower body, moderate (15 lb), after the run", "Wed": "core with band",
           "Thu": "upper body and core", "Fri": "short core and hips", "Sat": "mobility after the long run", "Sun": "full-body light"},
 "taper": {"Mon": "mobility", "Tue": "core and upper body, light", "Wed": "core with band", "Thu": "mobility",
           "Fri": "short core", "Sat": "mobility", "Sun": "mobility; race week: stretch only from Thursday"},
}
def pil_phase(w): return "base" if w <= 10 else "build" if w <= 18 else "race" if w <= 22 else "taper"

weeks = []
for w in range(1, n_weeks + 1):
    tue, thu, sat = sessions(w)
    mon, wed, sun, strength, xh = cross(w)
    # Split the week's running miles over the run days. Saturday is the long run (or the race /
    # half-marathon check); Monday is a run only from week 19 on.
    wk_mi = km[w] / MI
    sat_mi = 26.2 if w == 24 else 13.1 if w == 20 else long_run(w) / MI
    rest = max(0.0, wk_mi - sat_mi)
    split = {"tue": .38, "thu": .34, "fri": .28} if w < 19 else {"mon": .2, "tue": .3, "thu": .28, "fri": .22}
    if w == 1: split, rest = {}, 0.0
    if w == 24: split = {"tue": .4, "thu": .35, "fri": .25}
    day_mi = {d: round(rest * f * 2) / 2 for d, f in split.items()}
    if w == 24: day_mi = {"mon": 3.0, "tue": 5.0, "thu": 4.0, "fri": 2.0}      # race week: short and sharp
    if w == 20:   # half-marathon check week: Tue and Thu are easy
        tue = thu = "easy"
    if w >= 19 and w != 24 and "mon" in day_mi:
        mon = f"easy run {day_mi['mon']:g} mi, or bike 45 min"
    weeks.append({"w": w, "start": str((start + pd.Timedelta(weeks=w - 1)).date()), "phase": phase(w),
                  "km": km[w], "mi": round(km[w] / MI), "long": long_run(w), "long_mi": round(long_run(w) / MI, 1),
                  "mon": mon, "tue": miles(tue), "wed": wed, "thu": miles(thu), "sat": miles(sat), "sun": sun,
                  "strength": strength, "cross_h": xh, "pil": pil_phase(w), "day_mi": day_mi, "sat_mi": round(sat_mi, 1),
                  "note": C["fixed_weeks"].get(str(w), {}).get("note", "")})

for x in weeks:
    a = ADJ.get(str(x["w"]))
    if not a: continue
    x["note"] = a.get("note", x["note"])
    for k in ("strength", "cross_h", "day_mi", "long_day"):
        if k in a: x[k] = a[k]
    if "long_mi" in a: x["long_mi"] = a["long_mi"]
    for d, t in a.get("days", {}).items(): x[d.lower()] = t
    if "pilates" in a: x["pil_day"] = a["pilates"]
    if a.get("long_day", "Sat") != "Sat": x["sat_mi"] = 0

final12 = sum(km[w] for w in range(13, 25)) / 12

derived = [
    ["Usual weekly mileage before a marathon", f"{base_km / MI:.0f} mi", "average of the 12 weeks before each of my 4 marathons", "starting volume and the base for growth"],
    ["Weeks under 15 mi per block", f"{gap_weeks:.1f}", "same 4 blocks", "no week under 15 mi after Tahoe"],
    ["Peak week", f"{peak / MI:.0f} mi", f"{GROWTH} × usual volume, final 12 weeks average {final12 / MI:.0f} mi", "volume target"],
    ["Longest training runs", f"{LONG_MAX / MI:.0f} mi, {sum(n30)/len(n30):.1f} per block", "runs of 30-40 km in the 12 weeks before each marathon", f"{len(LONGEST_WEEKS)} runs of {LONG_MAX} km (weeks {sorted(LONGEST_WEEKS)}), one more than usual"],
    ["Easy heart rate now", f"{hr_now} bpm (was {hr_then})", f"monthly medians, road runs 5-25 km, at about {pace(easy_pace_now)}", f"easy-run cap {hr_now} bpm, set by heart rate not pace"],
    ["Running economy", f"+{economy_gain*100:.0f}% per heartbeat", "last 3 months vs Sep-Nov 2025", "more easy volume is what has worked"],
    ["Most even marathon", f"{fade_best}% slowdown ({best['race']}, {best['time']})", "watch mile laps, 4 races", f"first half at {pace(mp)}, no faster"],
    ["Sleep → resting HR", f"{sleep_beta:+.2f} (load {load_beta:+.2f})", "standardized regression, nights with watch data", "after a night under 6 h or resting HR +4 bpm: hard day becomes easy"],
    ["Garmin marathon prediction", P["marathon"], "Garmin, 20 Dec 2026", f"goal is {gap_to_goal//60:.0f} min {gap_to_goal%60:.0f} s faster"],
    ["Threshold pace", f"{pace(half_now)} → {pace(thr_goal)}", "predicted half pace now → same ratio at goal fitness", "Thursday sessions"],
    ["Interval pace", f"{pace(tenk_now)} → {pace(int_goal)}", "predicted 10K pace now → goal fitness", "Tuesday sessions"],
    ["Half marathon gate", f"{int(half_gate//3600)}:{int(half_gate%3600//60):02d}:{int(half_gate%60):02d}", "goal × (predicted half / predicted marathon)", "early-May half at or under this → race for 3:30"],
]

derived = [[miles(c).replace("30-25 mi", "19-25 mi").replace("5-15.5 mi", "3-15 mi") for c in r] for r in derived]
out = {"pilates": PILATES, "race": C["race"], "start": C["start"], "derived": derived, "weeks": weeks,
       "easy_hr": hr_now, "mp": pace(mp), "peak": peak, "base_km": round(base_km), "final12": round(final12), "base_mi": round(base_km / MI), "final12_mi": round(final12 / MI), "peak_mi": round(peak / MI)}
open("plan/plan.js", "w").write("const PLAN_OUT=" + json.dumps(out, separators=(",", ":")) + ";\n")

# ---------------- 4. Written plan ----------------
md = [f"# Spring 2027 plan: {C['race']['name']}, {C['race']['goal'][:4]}", "",
      f"Race: {pd.Timestamp(C['race']['date']).strftime('%a %-d %b %Y')}. {C['race']['course']}.",
      f"Generated by `plan/build_plan.py` from the analysis (`analysis/build_daily.py`). Edit `plan/constraints.json` and rerun; don't edit this file by hand.", "",
      "## What the analysis gives the plan", "", "| Input | Value | From | Used for |", "|---|---|---|---|"]
md += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in derived]
md += ["", "## Weeks", "", "Run miles per week; cross-training hours exclude daily pilates and the bike commute.", "",
       "| Week | Starts | Phase | Run mi | Mon | Tue | Wed | Thu | Fri | Sat | Sun | Strength | Cross h |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
md += [f"| {x['w']} | {x['start']} | {x['phase']} | {x['mi']} | {x['mon']} | {x['tue']} | {x['wed']} | {x['thu']} | {'—' if x['w'] == 1 else x.get('fri', 'easy run') + (' ' + str(x['long_mi']) + ' mi' if x.get('long_day') == 'Fri' else '')} | {x['sat']}{' (' + x['note'] + ')' if x['note'] else ''} | {x['sun']} | {x['strength']}× | {x['cross_h']} |" for x in weeks]
md += ["", "## Every week", "",
       f"- Easy runs (Mon, Fri, and the rest of Tue): under {hr_now} bpm, whatever the pace.",
       "- Cross-training replaces running volume, not quality: the Tue, Thu and Sat sessions stay. Skiing counts as aerobic time, not as a long run.",
       "- Daily pilates: Eleni Fit on YouTube, 20-30 min, with 15-25 lb dumbbells and bands. These sessions are also the strength work. Pick the video type by day (table below).",
       "- After a night under 6 h, or resting heart rate 4+ bpm above normal: swap that day's hard session for an easy run. Keep the long run; move it a day if needed.",
       "- On race day, run the first half at " + pace(mp) + ", no faster. The watch loses GPS in the tunnel: pace by effort there.", ""]
md += ["## Pilates by day (Eleni Fit video type)", "", "| Day | Base (wk 1-10) | Build (11-18) | Race-specific (19-22) | Taper (23-24) |", "|---|---|---|---|---|"]
md += [f"| {d} | " + " | ".join(PILATES[k][d] for k in ["base", "build", "race", "taper"]) + " |" for d in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]]
md += ["", "Heavy leg sessions go after the hard run on the same day, so easy days stay easy. Never heavy legs the day before the long run. Jumping barre or HIIT videos only in the base phase. Before a poor-sleep day's session (see the daily check), swap to core or mobility.", ""]
open("training-plan-spring-2027.md", "w").write("\n".join(md))

print(f"base {base_km:.1f} km/wk, gaps {gap_weeks:.1f}, peak {peak}, final-12 avg {final12:.1f}, easy HR {hr_now} (was {hr_then})")
print("mi:", [round(km[w] / MI) for w in range(1, 25)])
print("long:", [long_run(w) for w in range(1, 25)])
for d in derived: print(" ", d[0], "=", d[1])
