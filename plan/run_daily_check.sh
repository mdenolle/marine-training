#!/bin/zsh
# Called by launchd at 06:00 (~/Library/LaunchAgents/edu.uw.marathon.readiness.plist).
# Claude only does the Garmin calls; rules, git and logging run here, each with a time limit.
cd /Users/marinedenolle/GitHub/marathons-2027-28 || exit 1
mkdir -p data/logs
TODAY=$(date +%F); LOG=data/logs/readiness_$TODAY.log; PY=/Users/marinedenolle/anaconda3/bin/python
CL=/Users/marinedenolle/.local/bin/claude
echo "== $(date)" >> $LOG
FETCH=("mcp__garmin__get_sleep_data" "mcp__garmin__get_rhr_day" "Bash($PY -I plan/sleep_row.py *)" "Bash($PY -I plan/append_rhr.py *)" "Read")
# Three runs a day (see the launch agent): once last night's sleep and resting HR are both
# stored, later runs skip the Garmin fetch and only recompute readiness.
if grep -q "^$TODAY," data/sleep_nightly.csv 2>/dev/null && grep -q "^$TODAY," data/rhr_daily.csv 2>/dev/null; then
  echo "sleep and resting HR already stored for $TODAY: skipping fetch" >> $LOG
else
  timeout 600 $CL -p "$(sed "s/TODAY/$TODAY/g" plan/daily_check.md)" --allowedTools "${FETCH[@]}" >> $LOG 2>&1 || echo "fetch failed or timed out: $?" >> $LOG
fi
# print -r --, never echo: readiness.py emits JSON with \uXXXX escapes (the x in "6 x 20 s
# strides"). launchd gives the script no locale, and in the C locale zsh's echo aborts on
# such an escape with "character not in range", which killed the run before the commit below.
OUT=$($PY -I plan/readiness.py 2>>$LOG); print -r -- "$OUT" >> $LOG
ACTION=$(print -r -- "$OUT" | $PY -I -c "import json,sys;print(json.load(sys.stdin)['action'])" 2>/dev/null)
if [[ "$ACTION" == "replace" ]]; then
  SESSION=$(print -r -- "$OUT" | $PY -I -c "import json,sys;print(json.load(sys.stdin)['today'])")
  SWAP=("mcp__garmin__get_scheduled_workouts" "mcp__garmin__unschedule_workout" "mcp__garmin__create_run_workout" "mcp__garmin__schedule_workout")
  timeout 600 $CL -p "$(sed -e "s/TODAY/$TODAY/g" -e "s|SESSION|$SESSION|g" plan/garmin_swap.md)" --allowedTools "${SWAP[@]}" >> $LOG 2>&1 || echo "garmin swap failed: $?" >> $LOG
fi
git add plan/today.js && git commit -q -m "Readiness $TODAY" >> $LOG 2>&1 && timeout 120 git pull -q --rebase --autostash >> $LOG 2>&1 && timeout 120 git push -q >> $LOG 2>&1
echo "done $(date)" >> $LOG
