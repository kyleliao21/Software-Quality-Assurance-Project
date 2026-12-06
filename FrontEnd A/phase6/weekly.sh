#!/bin/bash
# weekly.sh - five simulated days of the Digital Games Distribution System.
#
# Usage:
#   ./weekly.sh                 run the whole week with the prepared session inputs
#   ./weekly.sh --interactive   same, but each day also pauses for one session you type by hand
#
# It calls daily.sh five times. Each day uses its own folder of transaction sessions
# (sessions/day1 ... sessions/day5). Day 1 starts from the files in data/
# Every later day starts from the three files the previous day's Back End
#
# Results (emptied and rebuilt on every run):
#   runs/day1 ... runs/day5     one folder per day, see daily.sh for what each holds
#   runs/week_summary.txt       the Back End's failed constraint log for each day
# Exit status: 0 if all five days succeeded, 1 otherwise.

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DAILY="$SCRIPT_DIR/daily.sh"
DATA_DIR="$SCRIPT_DIR/data"
SESSIONS_ROOT="$SCRIPT_DIR/sessions"
RUNS_DIR="$SCRIPT_DIR/runs"
DAYS=5

EXTRA=""
[ "$1" = "--interactive" ] && EXTRA="--interactive"

rm -rf "$RUNS_DIR"
mkdir -p "$RUNS_DIR"

# Day 1 starts from the prepared starting files
accounts="$DATA_DIR/users.txt"
games="$DATA_DIR/games.txt"
collection="$DATA_DIR/collection.txt"

summary="$RUNS_DIR/week_summary.txt"
: > "$summary"

for day in $(seq 1 $DAYS); do
    echo "=================== DAY $day ==================="
    out_dir="$RUNS_DIR/day$day"

    if ! bash "$DAILY" "$SESSIONS_ROOT/day$day" "$accounts" "$games" "$collection" "$out_dir" $EXTRA; then
        echo "weekly.sh: day $day failed, stopping."
        exit 1
    fi

    {
        echo "=== Day $day: Back End log ==="
        cat "$out_dir/backend_log.txt"
        echo
    } >> "$summary"

    # Tomorrow starts from today's new files
    accounts="$out_dir/new_accounts.txt"
    games="$out_dir/new_games.txt"
    collection="$out_dir/new_collection.txt"
    echo
done

echo "Week finished. Results are in $RUNS_DIR (see week_summary.txt)."
exit 0