Daily readiness check, part 1: fetch last night from Garmin. Run from the repository root. Do only these steps and edit no other file.
Today's date: TODAY.
1. If TODAY is already in data/sleep_nightly.csv, skip to step 2. Otherwise call mcp__garmin__get_sleep_data for TODAY. The result is saved to a file; run
   `/Users/marinedenolle/anaconda3/bin/python -I plan/sleep_row.py <saved file> data/sleep_nightly.csv`.
   If the result came back inline (no saved file), the watch recorded no sleep: do nothing.
2. Call mcp__garmin__get_rhr_day for TODAY. If it gives a resting heart rate and TODAY is not already in data/rhr_daily.csv, run
   `/Users/marinedenolle/anaconda3/bin/python -I plan/append_rhr.py TODAY <value>`.
3. Print one line: sleep hours (or none) and resting heart rate (or none).
