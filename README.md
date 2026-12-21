# Marathons 2027–28

One suggested marathon a month: the Pacific Northwest from April to July 2027, then Europe from September 2027 to June 2028, with dates, fees, sign-up windows, Boston qualifier status, travel and lodging notes.

Last checked 19 December 2026. Check each race site before booking.

## Pages

| Page | What it shows |
|---|---|
| [index.html](index.html) | the race calendar |
| [training.html](training.html) | weekly running km, VO2max, recovery, and the training plan |
| [analysis.html](analysis.html) | every daily series on one time axis, correlation heatmaps, running economy, marathon pacing |
| [map.html](map.html) | run routes and ski days |

---

# Reproduce this with your own data

The pipeline has three steps, and each one reads the output of the one before:

```
your Garmin / Strava data  →  data/*.csv, data/gpx/      (private, git-ignored)
        │
        ├─ analysis/build_daily.py   →  analysis/daily.js    (stats + daily series)
        ├─ analysis/build_routes.py  →  analysis/routes.js   (privacy-trimmed routes)
        │
        └─ plan/build_plan.py        →  plan/plan.js + training-plan-spring-2027.md
              (reads analysis/daily.js, data/daily.csv and plan/constraints.json)
```

The training plan is computed from the analysis. Change your data or your race, rerun, and the plan changes with it.

## 1. Requirements

- Python 3.10 or later with `pandas` and `numpy`. The route builder uses only the standard library.
- A Garmin watch for runs, overnight sleep, resting heart rate, HRV and VO2max. Strava is optional; it was used here only for activity names and ski days.
- Any static web server to view the pages locally, for example `python -m http.server 8765`. Open the pages over `http://`, not as files: the map's OpenStreetMap tiles refuse `file://` pages.

## 2. Connect Garmin and Strava to Claude Code

The data here was pulled by asking Claude Code, which talks to both services through MCP servers. You can skip this section if you fill `data/` some other way (step 3).

**Garmin Connect** ([Taxuspt/garmin_mcp](https://github.com/Taxuspt/garmin_mcp), runs with `uvx`, so install [uv](https://docs.astral.sh/uv/) first):

```bash
claude mcp add garmin -- uvx --from git+https://github.com/Taxuspt/garmin_mcp garmin-mcp
```

The first time you call a Garmin tool it asks you to sign in with your Garmin Connect email and password (and a code, if you use two-factor sign-in) and caches a token, so later sessions connect on their own. See the project's README for the current sign-in steps. Check it works by asking Claude "get my Garmin user profile".

**Strava** ([@r-huijts/strava-mcp-server](https://github.com/r-huijts/strava-mcp)):

1. Create your own Strava API application at https://www.strava.com/settings/api. Every field is required, including an icon (any small square image). Set **Authorization Callback Domain** to `localhost`; the website can be `http://localhost`. Save, and keep the page open: it shows your Client ID and Client Secret.
2. Add the server:
   ```bash
   claude mcp add strava -- npx -y @r-huijts/strava-mcp-server
   ```
3. Ask Claude "connect my Strava account". A page opens on `localhost`: paste the Client ID and Client Secret there, then approve access on Strava. You have about 5 minutes before it times out. The server saves the credentials under `~/.config/`, so you do this once.
4. Never paste the Client Secret into the chat or commit it.

Restart Claude Code after adding a server. `claude mcp list` shows whether each one is connected.

**What to ask for.** For example: "pull my Garmin runs for the last 18 months into data/garmin_runs_<start>_<end>.csv", "get my nightly sleep, resting heart rate and HRV into data/nightly_recovery.csv", "get my weekly running VO2max" (Garmin gives 90 days per call), "download the GPX for each run into data/gpx/", "get the mile laps of my marathons". Check each file against the columns below.

## 3. Get your data into `data/`

`data/` is in `.gitignore`. Keep it that way: it holds heart rate, sleep and raw GPS tracks.

Without Claude, a Garmin Connect export, the `garminconnect` Python package, or typing by hand all work. Only the file layout matters.

| File | Columns | Source |
|---|---|---|
| `data/garmin_runs_<start>_<end>.csv` | `start_time, distance_km, duration_min, avg_hr_bpm, elev_gain_m` | one row per run. The newest file matching the pattern is used |
| `data/nightly_recovery.csv` | `date, sleep_h, rhr, hrv` (extra columns are ignored) | one row per night. Gaps are fine |
| `data/vo2max_weekly.csv` | `week_start, vo2max` | Garmin running VO2max, one value per week (Monday). Garmin returns at most 90 days per request |
| `data/marathon_mile_splits.csv` | `race, date, official_time, mile_seconds, final_partial_m, final_partial_s` | per race: lap seconds for each watch mile, space-separated, then the final partial lap |
| `data/gpx/<activity_id>.gpx` | GPX track | one file per run, for the map only. Treadmill runs give empty files; they are skipped |

Watches measure races slightly long. Race paces in the scripts use the official distance (42.195 km, 21.0975 km), never the watch distance.

## 4. Change the personal values

Some values are still written into the code. Edit these before the first run:

| File | What to change |
|---|---|
| `analysis/build_daily.py` | the date range on the `idx = pd.date_range(...)` line, and the `races` list of your marathon dates |
| `analysis/build_routes.py` | `RACES` (your race dates and names) and `PLACES` (labels for each 1° grid cell where you ran) |
| `analysis/ski.js` | your ski days, typed from Strava: date, type (`downhill`, `uphill`, `xc`), km, name, and one point at the ski area. Leave the list empty if you don't ski |
| `analysis.html` | `RACES` and the dates in the range buttons (`ranges`) |
| `training.html` | the race table (`RACES`, `MW`), the chart's first and last week, and the headline numbers at the top |
| `plan/constraints.json` | race name, date and goal time; plan start date; any weeks already fixed (travel, already scheduled); your current Garmin race predictions; training days |
| `log.js` | your illness, injury and workload entries (start it empty) |

## 5. Build

Run from the repository root, in this order:

```bash
python analysis/build_daily.py     # daily table, correlations, regressions, economy, pacing
python analysis/build_routes.py    # only if you want the map
python plan/build_plan.py          # reads the analysis, writes the plan
python -m http.server 8765         # then open http://localhost:8765/training.html
```

`build_plan.py` prints what it took from the analysis (usual weekly km, peak week, easy-run heart-rate cap, paces). Read that before trusting the plan.

## 6. How the plan uses the analysis

| Plan setting | Rule | Analysis input |
|---|---|---|
| Starting volume | 1.05 × usual km | average weekly km in the 12 weeks before each past marathon |
| Peak week | 1.5 × usual km × 1.14 | same; the step size is a choice in `GROWTH` |
| Weekly increase | under 10%, a lighter week every 3–5 weeks | — |
| Longest run | capped at your longest training run before past marathons | runs in the 12-week blocks |
| Easy runs | under your current easy-run heart rate | monthly median heart rate on road runs of 5–25 km |
| Threshold and interval paces | Garmin half and 10K predictions, moved toward goal fitness by week 20 | `constraints.json` |
| Race pacing | even first half at goal pace | slowdown between halves in past marathons |
| Recovery rule | short night or high resting HR turns a hard day easy | regression of resting HR on sleep and running load |
| Half-marathon check | goal × (predicted half ÷ predicted marathon) | Garmin predictions |

You need at least one past marathon with a 12-week build in the run file; with none, set a starting volume by hand in `build_plan.py`. The recovery rule needs several weeks of overnight watch wear to mean anything.

## 7. Privacy before you publish

- Only `analysis/*.js`, `plan/plan.js` and the HTML pages are published; raw files stay in `data/`.
- The map hides only the area around home: points within `HOME_R` (300 m) of home are removed from the published routes, and the page dims a larger circle shifted off-centre so it doesn't mark the house. Set `GUESS` in `build_routes.py` near your own home; home is then taken from where your runs start and finish, so the address itself is never stored.
- `analysis/daily.js` publishes your daily sleep, resting heart rate and HRV. Delete those columns in `build_daily.py` if you don't want them public.

This is a personal planning tool, not medical or coaching advice.
