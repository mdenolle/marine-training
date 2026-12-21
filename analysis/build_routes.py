"""Turn Garmin GPX files into analysis/routes.js for map.html.

Privacy: only the home area is hidden (see HOME below); all other routes are continuous.
Routes are thinned to about one point every 40 m and rounded to 4 decimals (~10 m).

Inputs (git-ignored): data/gpx/<activity_id>.gpx, data/garmin_runs_*.csv
Run:  ~/anaconda3/bin/python analysis/build_routes.py
"""
import glob, json, math, os, re
import xml.etree.ElementTree as ET

STEP_M = 40
RACES = {"2025-11-30": "First marathon", "2026-06-13": "Second marathon",
         "2026-10-04": "Marathon", "2026-11-29": "Seattle Marathon"}


def hav(a, b):
    R = 6371000.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def read_gpx(path):
    pts, t0 = [], None
    for ev, el in ET.iterparse(path):
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "time" and t0 is None and el.text:
            t0 = el.text[:10]
        if tag == "trkpt":
            pts.append((float(el.get("lat")), float(el.get("lon"))))
            el.clear()
    return pts, t0


tracks = {}
for f in sorted(glob.glob("data/gpx/*.gpx")):
    try:
        tracks[f] = read_gpx(f)
    except ET.ParseError:
        print("skip unreadable", f)
# Privacy: one home zone only. Home = median of the run starts/finishes near a private seed point and
# (street redacted) (the address itself is never stored). Points within HOME_R of home are
# removed; everything else stays continuous. map.html dims a larger circle, shifted off-centre
# so its middle doesn't mark the house.
import statistics as _st
GUESS = (REDACTED)
ENDS = [p for pts, _ in tracks.values() if len(pts) >= 10 for p in (pts[0], pts[-1])]
_near = [p for p in ENDS if hav(p, GUESS) < 400]
HOME = (_st.median(p[0] for p in _near), _st.median(p[1] for p in _near))
HOME_R = 300
DIM_R = 550
DIM_C = (round(HOME[0] + REDACTED, 4), round(HOME[1] - REDACTED, 4))   # ~150 m off home, still covers the zone
assert hav(HOME, DIM_C) + HOME_R < DIM_R
def in_zone(p):
    return hav(p, HOME) < HOME_R

# Place names for 1-degree cells of each run's start (labels only; starts are not published)
PLACES = {(48,-122):("Seattle area","USA"),(26,-80):("Miami","USA"),(38,-120):("Sierra Nevada, California","USA"),
 (39,-77):("Washington, DC","USA"),(49,-2):("Brittany","France"),(42,12):("Rome","Italy"),(47,-120):("Central Washington","USA"),
 (38,-122):("San Francisco and Marin","USA"),(30,-91):("Baton Rouge, Louisiana","USA"),(47,-114):("Missoula, Montana","USA"),
 (64,-22):("Reykjavik","Iceland"),(34,-118):("Los Angeles","USA"),(48,16):("Vienna","Austria"),(35,-90):("Memphis, Tennessee","USA"),
 (48,-121):("North Cascades, Washington","USA"),(20,-156):("Maui, Hawaii","USA"),(48,12):("Munich","Germany"),
 (46,-123):("Portland area, Oregon","USA"),(47,-121):("Snoqualmie and Cle Elum, Washington","USA"),(49,-123):("Vancouver","Canada"),
 (48,-120):("Methow Valley, Washington","USA")}

routes = []
for f, (pts, day) in tracks.items():
    if len(pts) < 10:
        continue  # treadmill or no GPS
    cum = [0.0]
    for a, b in zip(pts, pts[1:]):
        cum.append(cum[-1] + hav(a, b))
    total = cum[-1]
    # segments outside every privacy zone; a gap starts a new segment
    segs, cur, last = [], [], -1e9
    for p, c in zip(pts, cum):
        if in_zone(p):
            if len(cur) > 1: segs.append(cur)
            cur, last = [], -1e9
            continue
        if c - last >= STEP_M:
            cur.append([round(p[0], 4), round(p[1], 4)]); last = c
    if len(cur) > 1: segs.append(cur)
    keep = segs
    if not keep:
        continue
    km = round(total / 1000, 1)
    kind = "race" if day in RACES and km > 40 else ("long" if km >= 19 else "run")
    routes.append({"id": int(re.sub(r"\D", "", os.path.basename(f))), "d": day, "km": km,
                   "k": kind, "name": RACES.get(day, "") if kind == "race" else "", "c": keep,
                   "pl": PLACES.get((round(pts[0][0]), round(pts[0][1])), ("Elsewhere", "?"))})

routes.sort(key=lambda r: r["d"])
open("analysis/routes.js", "w").write("const ROUTES=" + json.dumps(routes, separators=(",", ":")) + ";\nconst DIM=" + json.dumps({"c": DIM_C, "r": DIM_R}) + ";\n")
n_pts = sum(len(sg) for r in routes for sg in r["c"])
print(f"{len(routes)} routes, {n_pts} points, {os.path.getsize('analysis/routes.js')/1e6:.2f} MB;",
      {k: sum(r['k'] == k for r in routes) for k in ("race", "long", "run")})
