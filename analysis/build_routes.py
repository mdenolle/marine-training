"""Turn Garmin GPX files into analysis/routes.js for map.html.

Privacy: each run loses every point within 500 m of its own start and finish. Points
used as a start or finish by 3+ runs (home, work, usual trailheads) become shared zones,
removed from every route, so they stay hidden even when another run passes them.
Routes are thinned to about one point every 40 m and rounded to 4 decimals (~10 m).

Inputs (git-ignored): data/gpx/<activity_id>.gpx, data/garmin_runs_*.csv
Run:  ~/anaconda3/bin/python analysis/build_routes.py
"""
import glob, json, math, os, re
import xml.etree.ElementTree as ET

TRIM_M = 500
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
ENDS = [p for pts, _ in tracks.values() if len(pts) >= 10 for p in (pts[0], pts[-1])]
# Shared zones: start/finish points used by at least MIN_SHARED runs (home, work, a usual
# trailhead). A one-off start, e.g. a park parking lot, only hides that run's own ends;
# otherwise one start near a park would erase the park from every route through it.
MIN_SHARED = 3
ZONES = [z for z in ENDS if sum(hav(z, o) < TRIM_M for o in ENDS) >= MIN_SHARED]
# grid index of zone centres for fast lookup (cells ~0.01 deg)
grid = {}
for z in ZONES:
    grid.setdefault((round(z[0], 2), round(z[1], 2)), []).append(z)
def in_zone(p):
    ci, cj = round(p[0], 2), round(p[1], 2)
    for di in (-0.01, 0, 0.01):
        for dj in (-0.01, 0, 0.01):
            for z in grid.get((round(ci + di, 2), round(cj + dj, 2)), ()):
                if hav(p, z) < TRIM_M:
                    return True
    return False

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
    if total < 2 * TRIM_M + 500:
        continue
    # segments outside every privacy zone; a gap starts a new segment
    segs, cur, last = [], [], -1e9
    for p, c in zip(pts, cum):
        if in_zone(p) or hav(p, pts[0]) < TRIM_M or hav(p, pts[-1]) < TRIM_M:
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
open("analysis/routes.js", "w").write("const ROUTES=" + json.dumps(routes, separators=(",", ":")) + ";\n")
n_pts = sum(len(sg) for r in routes for sg in r["c"])
print(f"{len(routes)} routes, {n_pts} points, {os.path.getsize('analysis/routes.js')/1e6:.2f} MB;",
      {k: sum(r['k'] == k for r in routes) for k in ("race", "long", "run")})
