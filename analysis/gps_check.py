"""Watch and Strava distance against the official marathon distance, and where the error enters.
Reads git-ignored data/gpx and data/strava_18907365585.json. Prints only."""
import re, json, glob, datetime as D
import numpy as np
OFF = 42195.0; MI = 1609.344
RACES = [("2025-11-30", 21134402488, 42250), ("2026-06-13", 23237866422, 42730.5), ("2026-10-04", 24606783007, 42530.9), ("2026-11-29", 25239127292, 42412.6)]
pt = re.compile(r'<trkpt lat="([-\d.]+)" lon="([-\d.]+)">(.*?)</trkpt>', re.S)
def load(i):
    f = [f for f in glob.glob("data/gpx/*.gpx") if str(i) in f][0]
    P = pt.findall(open(f).read())
    la, lo = np.array([float(p[0]) for p in P]), np.array([float(p[1]) for p in P])
    t = np.array([D.datetime.fromisoformat(re.search(r"<time>(.*?)</time>", p[2])[1].replace("Z", "+00:00")).timestamp() for p in P])
    return t, la, lo
def xy(la, lo, a0, o0): return np.radians(lo - o0) * 6371008.8 * np.cos(np.radians(a0)), np.radians(la - a0) * 6371008.8
def path(x, y): return np.hypot(np.diff(x), np.diff(y))
G = {}
for d, i, w in RACES:
    t, la, lo = load(i); x, y = xy(la, lo, la[0], lo[0]); G[d] = (t, la, lo); s = path(x, y)
    k = np.ones(9) / 9  # 9-point moving average removes second-to-second jitter
    gap = np.diff(t) > 10; sm = path(np.convolve(x, k, "valid"), np.convolve(y, k, "valid")).sum()
    print(d, "watch=Strava %.2f mi  %+.2f%%  (%+.0f ft) | raw track %.2f mi %+.2f%% | smoothed %.2f mi %+.2f%% | gaps>10s %d longest %.0f s | start %.5f,%.5f" % (
        w / MI, (w / OFF - 1) * 100, (w - OFF) * 3.2808, s.sum() / MI, (s.sum() / OFF - 1) * 100, sm / MI, (sm / OFF - 1) * 100, gap.sum(), np.diff(t).max(), la[0], lo[0]))
# June 2026: tunnel gap
t, la, lo = G["2026-06-13"]; j = np.argmax(np.diff(t)); t0, t1 = t[j] - t[0], t[j + 1] - t[0]
x, y = xy(la, lo, la[j], lo[j]); line = np.hypot(x[j + 1], y[j + 1])
q = json.load(open("data/strava_18907365585.json")); T, X = np.array(q["time"]), np.array(q["distance"])
f = lambda u: np.interp(u, T, X); v = np.diff(X) / np.diff(T)
print("\nJune gap %.0f-%.0f s; straight line %.2f mi; watch counted %.2f mi inside gap, %.2f mi incl. 60 s after" % (t0, t1, line / MI, (f(t1) - f(t0)) / MI, (f(t1 + 60) - f(t0)) / MI))
b = np.argmax(v); print("largest stream jump %.0f m in %d s at t=%d, mile %.2f" % (X[b+1]-X[b], T[b+1]-T[b], T[b], X[b] / MI))
raw = np.concatenate([[0], np.cumsum(path(*xy(la, lo, la[0], lo[0])))])
print("before gap: watch %.0f m raw %.0f | after gap: watch %.0f raw %.0f | watch total outside gap %.0f, official minus line %.0f" % (f(t0), raw[j], X[-1]-f(t1), raw[-1]-raw[j+1], f(t0)+X[-1]-f(t1), OFF-line))
# are the two Seattle races the same course?
A, B = G["2025-11-30"], G["2026-11-29"]
ax, ay = xy(A[1], A[2], A[1][0], A[2][0]); bx, by = xy(B[1], B[2], A[1][0], A[2][0])
n = np.array([np.hypot(ax - u, ay - z).min() for u, z in zip(bx[::10], by[::10])])
print("\nNov 2026 points within 30 m of the Nov 2025 track: %.0f%%, median offset %.1f m" % ((n < 30).mean() * 100, np.median(n)))
