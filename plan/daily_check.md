Daily readiness check, part 1: fetch last night from Garmin. Run from the repository root. Do only these steps and edit no other file.
Today's date: TODAY.
1. If TODAY is already in data/sleep_nightly.csv, skip to step 2. Otherwise call mcp__garmin__get_sleep_data for TODAY. The result is saved to a file; run
   `/Users/marinedenolle/anaconda3/bin/python -I plan/sleep_row.py <saved file> data/sleep_nightly.csv`.
   If the result came back inline (no saved file), the watch recorded no sleep: do nothing.
2. Call mcp__garmin__get_rhr_day for TODAY. If it gives a resting heart rate and TODAY is not already in data/rhr_daily.csv, run
   `/Users/marinedenolle/anaconda3/bin/python -I plan/append_rhr.py TODAY <value>`.
3. Call mcp__garmin__get_activities_by_date for TODAY to TODAY. Skiing comes back with type
   "other" and a name ending in "Skiing" (resort, backcountry and cross-country all look the
   same; the fields tell them apart). For each such activity run one command, which ignores any
   activity already stored:
   `/Users/marinedenolle/anaconda3/bin/python -I plan/append_ski.py --row 'TODAY|START|KM|MINUTES|GAIN_M|LOSS_M|STEPS|AVG_HR|CALORIES|ID|NAME'`
   Pass several --row arguments in one command if there were several. Distances are in km and
   durations in minutes, so convert from the metres and seconds Garmin returns. If there were
   no ski activities, do nothing.
4. Print one line: sleep hours (or none), resting heart rate (or none), and ski hours (or none).
