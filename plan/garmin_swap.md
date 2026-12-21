Daily readiness check, part 2: replace today's hard workout on the Garmin calendar. Today's date: TODAY. New session: SESSION.
1. Call mcp__garmin__get_scheduled_workouts for TODAY only. If a workout is scheduled TODAY, call mcp__garmin__unschedule_workout on that scheduled entry (do not delete the workout itself).
2. Create an easy run with mcp__garmin__create_run_workout named "Easy (readiness) TODAY" matching SESSION (45 minutes easy if it gives minutes; the miles given for a shortened long run), then mcp__garmin__schedule_workout for TODAY.
3. Touch no other date. Print one line: what was unscheduled and what was scheduled.
