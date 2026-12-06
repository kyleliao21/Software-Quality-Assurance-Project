#!/bin/bash
# daily.sh - one simulated day of the Digital Games Distribution System.
#
# Usage:
#   ./daily.sh SESSIONS_DIR OLD_ACCOUNTS OLD_GAMES OLD_COLLECTION OUT_DIR [--interactive]
#
#   SESSIONS_DIR    folder of transaction session inputs (*.inp); each one is typed into
#                   its own run of the Front End
#   OLD_ACCOUNTS    current user accounts file
#   OLD_GAMES       available games file 
#   OLD_COLLECTION  game collection file
#   OUT_DIR         everything this run produces is written here
#   --interactive   (optional) before merging, run one extra Front End session that you
#                   type by hand on the keyboard
#
# What it does:
#   1. runs the Front End once per session input; each session's daily transaction
#      file is saved separately in OUT_DIR/transactions/
#   2. concatenates those files, plus one empty session (just a 00 record) at the
#      end, into OUT_DIR/merged.atf (the Merged Daily Transaction File)
#   3. runs the Back End on the merged file, writing OUT_DIR/new_accounts.txt,
#      OUT_DIR/new_games.txt and OUT_DIR/new_collection.txt
#
# The Front End and the Back End are two separate programs that only talk through text files. 
# Exit status: 0 on success, 1 if anything failed.


SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
FRONTEND_DIR="$SCRIPT_DIR/../FrontEndA/phase2"
FRONTEND="$FRONTEND_DIR/frontend"
BACKEND="$SCRIPT_DIR/../backend/main.py"

# Arguments
if [ $# -lt 5 ]; then
    sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'
    exit 1
fi
SESSIONS_DIR="$1"
OLD_ACCOUNTS="$2"
OLD_GAMES="$3"
OLD_COLLECTION="$4"
OUT_DIR="$5"
INTERACTIVE=0
[ "$6" = "--interactive" ] && INTERACTIVE=1

for needed in "$OLD_ACCOUNTS" "$OLD_GAMES" "$OLD_COLLECTION"; do
    if [ ! -f "$needed" ]; then
        echo "daily.sh: input file not found: $needed"
        exit 1
    fi
done
if [ ! -d "$SESSIONS_DIR" ]; then
    echo "daily.sh: sessions folder not found: $SESSIONS_DIR"
    exit 1
fi

# Find a working Python (python3 on Linux/Mac, python or py on Windows)
PYTHON=""
for candidate in python3 python py; do
    if command -v "$candidate" > /dev/null 2>&1 && "$candidate" -c "" > /dev/null 2>&1; then
        PYTHON="$candidate"
        break
    fi
done
if [ -z "$PYTHON" ]; then
    echo "daily.sh: Python was not found (tried python3, python, py)."
    exit 1
fi

# Build the Front End so the run always uses the latest code
# Git Bash on Windows often has no "make", so try make, then mingw32-make, and finally call g++ directly with the same flags the Makefile uses
needs_build() {
    # true if there is no program yet, or any source file is newer than it
    local program=""
    [ -f "$FRONTEND" ] && program="$FRONTEND"
    [ -f "$FRONTEND.exe" ] && program="$FRONTEND.exe"
    [ -z "$program" ] && return 0
    [ -n "$(find "$FRONTEND_DIR/src" \( -name '*.cpp' -o -name '*.h' \) -newer "$program" 2>/dev/null)" ]
}

build_frontend() {
    if command -v make > /dev/null 2>&1; then
        make -s -C "$FRONTEND_DIR"
    elif command -v mingw32-make > /dev/null 2>&1; then
        mingw32-make -s -C "$FRONTEND_DIR"
    elif command -v g++ > /dev/null 2>&1; then
        echo "make was not found; building the Front End with g++ directly..."
        (cd "$FRONTEND_DIR" && g++ -std=c++17 -Wall -Wextra -o frontend src/*.cpp)
    else
        return 1
    fi
}

if needs_build; then
    if ! build_frontend; then
        echo "daily.sh: could not build the Front End (no make, mingw32-make or g++ found)."
        exit 1
    fi
fi

# Start with an empty output folder 
rm -rf "$OUT_DIR"
mkdir -p "$OUT_DIR/transactions" "$OUT_DIR/terminal" "$OUT_DIR/inputs"

# Step 1: Run the Front End once per session
# The Front End APPENDS to its transaction file at every logout, so each session gets a brand new file name that is deleted first
session_files=()
session_count=0
for input_file in "$SESSIONS_DIR"/*.inp; do
    [ -e "$input_file" ] || { echo "daily.sh: no *.inp files in $SESSIONS_DIR"; exit 1; }
    name=$(basename "$input_file" .inp)
    transaction_file="$OUT_DIR/transactions/$name.atf"
    rm -f "$transaction_file"

    echo "Front End session: $name"
    "$FRONTEND" "$OLD_ACCOUNTS" "$OLD_GAMES" "$OLD_COLLECTION" "$transaction_file" \
        < "$input_file" > "$OUT_DIR/terminal/$name.out" 2>&1
    cp "$input_file" "$OUT_DIR/inputs/"

    # A session that never reaches logout writes no transaction file at all
    if [ -e "$transaction_file" ]; then
        session_files+=("$transaction_file")
    else
        echo "  (no logout in this session, so it recorded no transactions)"
    fi
    session_count=$((session_count + 1))
done

# Optional: one session typed by hand
if [ "$INTERACTIVE" -eq 1 ]; then
    transaction_file="$OUT_DIR/transactions/zz_interactive.atf"
    rm -f "$transaction_file"
    echo
    echo "Interactive Front End session - type login, your commands, then logout:"
    "$FRONTEND" "$OLD_ACCOUNTS" "$OLD_GAMES" "$OLD_COLLECTION" "$transaction_file"
    [ -e "$transaction_file" ] && session_files+=("$transaction_file")
    session_count=$((session_count + 1))
fi

# Step 2: Merge
# The merged file ends with an empty session: one that holds only a 00 record
last_file="$OUT_DIR/transactions/empty_session.atf"
rm -f "$last_file"
first_user=$(head -n 1 "$OLD_ACCOUNTS" | cut -c1-15 | sed 's/ *$//')
printf 'login\n%s\nlogout\n' "$first_user" \
    | "$FRONTEND" "$OLD_ACCOUNTS" "$OLD_GAMES" "$OLD_COLLECTION" "$last_file" \
    > "$OUT_DIR/terminal/empty_session.out" 2>&1
if [ ! -e "$last_file" ]; then
    # Fallback: write the same 00 record the Front End writes
    printf '00%20s000000.00\n' "" > "$last_file"
fi
session_files+=("$last_file")

merged="$OUT_DIR/merged.atf"
cat "${session_files[@]}" > "$merged"
echo
echo "Merged $session_count session(s) + 1 empty session into $merged"

# Step 3: Run the Back End
echo "Running the Back End..."
"$PYTHON" "$BACKEND" "$merged" "$OLD_ACCOUNTS" "$OLD_GAMES" "$OLD_COLLECTION" \
    "$OUT_DIR/new_accounts.txt" "$OUT_DIR/new_games.txt" "$OUT_DIR/new_collection.txt" \
    | tee "$OUT_DIR/backend_log.txt"
backend_status=${PIPESTATUS[0]}

if [ "$backend_status" -ne 0 ]; then
    echo "daily.sh: the Back End stopped with a fatal error (exit status $backend_status)."
    exit 1
fi

errors=$(grep -c '^ERROR:' "$OUT_DIR/backend_log.txt")
echo "Done. Back End logged $errors failed constraint(s)."
echo "New files: $OUT_DIR/new_accounts.txt  new_games.txt  new_collection.txt"
exit 0