# Digital Games Distribution System

**CSCI 3060U | Group 26 – Verify Games** (Saad, Ashwin, Kyle)

A console mock-up of a Steam style games store. It has two separate programs that only communicate through text files:

- **Front End** (C++): a point-of-sale terminal where users log in and buy, sell and manage games during the day.
- **Back End** (Python): an overnight batch job that applies the day's transactions to the master files.

Phase 6 adds two Bash scripts that run the Front End and Back End together: a **Daily** script (one day) and a **Weekly** script (five days in a row).

---

## Folder layout

```
FrontEnd A/
├── FrontEndA/
│   ├── phase2/            Front End source (src/), Makefile, sample data
│   └── phase3/            Front End requirements tests (inputs, expected outputs, run_tests.sh)
├── backend/               Back End source (Python) and tests/ (pytest)
└── phase6/
    ├── daily.sh           one simulated day
    ├── weekly.sh          five simulated days (calls daily.sh five times)
    ├── make_sessions.sh   creates the transaction session inputs in sessions/
    ├── data/              starting accounts, games and collection files for day 1
    ├── sessions/          day1 ... day5: one .inp file per Front End session
    └── runs/              results of the last weekly run (day1 ... day5)
```

---

## Requirements

- Bash: Linux, macOS, or **Git Bash / WSL on Windows**
- g++ with C++17 (`make` is optional; the scripts fall back to g++ if it is missing)
- Python 3.8 or newer
- pytest, only to run the Back End unit tests: `pip install pytest pytest-cov`

---

## Running the scripts

Run from the `phase6/` folder.

**The whole week**

```
bash make_sessions.sh        # once: creates sessions/day1 ... day5
bash weekly.sh
```

Day 1 starts from `data/`. Each later day starts from the three files the previous day's Back End wrote. Results are in `runs/day1` to `runs/day5`, and `runs/week_summary.txt` collects the Back End's error log for each day.

**One day**

```
bash daily.sh SESSIONS_DIR OLD_ACCOUNTS OLD_GAMES OLD_COLLECTION OUT_DIR
bash daily.sh sessions/day1 data/users.txt data/games.txt data/collection.txt runs/my_day
```

**Type a session yourself**

Add `--interactive` to either script. Before the Back End runs, one extra Front End session starts on your keyboard: enter `login`, a username, your commands, then `logout`.

```
bash weekly.sh --interactive
```

**What each Daily run does**

1. Runs the Front End once for every `.inp` file in the sessions folder; each session's transaction file is saved separately in `transactions/`.
2. Joins those files into `merged.atf` and adds one empty session (just a `00` record) at the end.
3. Runs the Back End on `merged.atf` and the three old files; it writes the three new files and prints a log of every transaction that broke a rule.

**What a day's folder (`runs/dayN/`) contains**

| File | Contents |
|---|---|
| `inputs/` | Copy of the session inputs that were used |
| `transactions/*.atf` | One daily transaction file per session |
| `terminal/*.out` | What the Front End printed in each session |
| `merged.atf` | The Merged Daily Transaction File |
| `new_accounts.txt`, `new_games.txt`, `new_collection.txt` | New master files (input for the next day) |
| `backend_log.txt` | The Back End's `ERROR:` log for that day |

---

## The Front End (C++, `FrontEndA/phase2`)

Reads the current accounts, available games and game collection files, then processes one transaction at a time typed on the console. At logout it appends the session's records to a daily transaction file.

```
cd FrontEndA/phase2
make
./frontend users.txt games.txt collection.txt transactions.atf
```

| Command | What it does | Who can use it |
|---|---|---|
| `login`, `logout` | Start and end a session (only one session at a time) | Everyone |
| `create`, `delete` | Create or remove a user | Admin; an Account Manager cannot create or delete admins |
| `sell` | Put a game up for sale | Everyone except buy-standard and Account Managers |
| `buy` | Buy a game from a seller | Everyone except sell-standard; Account Managers cannot buy |
| `refund` | Move credit from a seller to a buyer | Admin / Account Manager |
| `addcredit` | Add credit to an account (max $1,000 per session) | Everyone; admins choose the account |
| `list`, `listaccounts`, `search` | Browse games and accounts | See program |

**User types:** `AA` admin, `AM` account manager (admin rights, but cannot buy or sell), `FS` full-standard, `BS` buy-standard, `SS` sell-standard.

**Transaction codes written to the daily file:** `01` create, `02` delete, `03` sell, `04` buy, `05` refund, `06` add credit, `00` end of session.

The Front End never crashes on bad input; it prints an error and asks again. Its requirements tests are in `FrontEndA/phase3` (`SKIP_BUILD=1 bash run_tests.sh`): 147 tests, all passing.

---

## The Back End (Python, `backend/`)

Reads the merged transaction file plus the three old files and writes three new ones.

```
cd backend
python3 main.py MERGED OLD_ACCOUNTS OLD_GAMES OLD_COLLECTION NEW_ACCOUNTS NEW_GAMES NEW_COLLECTION
```

Exit status is `0` when the run finished (failed rules are only logged) and `1` after a fatal error such as an unreadable or corrupt file (nothing is written in that case).

| Module | Purpose |
|---|---|
| `main.py` | Entry point: checks the arguments, runs the Back End, sets the exit status |
| `back_end.py` | `BackEnd`: load the old files → apply every transaction → write the new files |
| `file_manager.py` | `FileManager`: all file reading and writing |
| `transaction_parser.py` | `TransactionParser`: turns a transaction line into a `Transaction` |
| `transaction_processor.py` | `TransactionProcessor`: applies each transaction and enforces the rules |
| `stores.py` | In-memory `UserStore`, `GameStore` and `CollectionStore` |
| `models.py`, `constants.py`, `formatting.py`, `errors.py` | Data classes, field widths and limits, text/money helpers, error log |


Unit tests (pytest) are in `backend/tests/`:

```
cd backend
pytest -v                                      # 170 tests
pytest --cov=. --cov-report=term-missing       # statement coverage
```

---
