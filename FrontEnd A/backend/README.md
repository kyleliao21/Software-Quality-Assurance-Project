# Phase 5 – Back End Unit Testing

**CSCI 3060U | Group 26 – Verify Games** (Saad, Ashwin, Kyle)

This document describes the white box unit tests for the Python Back End (pytest).

---

## Overview

| Item | Detail |
|---|---|
| Framework | pytest (run in PyCharm or the terminal), pytest-cov for coverage |
| Total tests | **170** |
| Statement coverage | Every method of the Back End |
| Path coverage | **`TransactionParser.parse`** (13 paths, 13 tests) |
| First run (Phase 4 code) | 156 passed, 14 failed |
| After fixes | 170 passed, 0 failed |

---

## Requirements

```
pip install pytest pytest-cov
```

---

## Test folder layout

All tests are in `backend/tests/`:

| File | Tests | What it covers |
|---|---|---|
| `conftest.py` | – | Puts `backend/` on the import path |
| `helpers.py` | – | Builders for test data (fixed-width lines, fake processors and file managers) |
| `test_formatting.py` | 24 | `pad_right`, `parse_cents`, `format_cents` |
| `test_models.py` | 3 | `User.has_enough_credit` |
| `test_errors.py` | 6 | `ErrorLog`, `fatal_message`, `FatalError` |
| `test_stores.py` | 26 | `UserStore`, `GameStore`, `CollectionStore` |
| `test_transaction_parser.py` | 33 | `TransactionParser` (**includes the 13 path-coverage tests**) |
| `test_file_manager.py` | 31 | `FileManager` reading, writing and helper methods |
| `test_transaction_processor.py` | 33 | `TransactionProcessor`: create, delete, sell, add credit, buy, refund |
| `test_back_end.py` | 8 | `BackEnd` including a whole-day end-to-end run |
| `test_main.py` | 6 | `main()` exit codes and the script entry point |
| **Total** | **170** | |

---

## How to run the tests

Run from the `backend/` folder.

**In PyCharm:** right-click the `tests` folder and choose *Run 'pytest in tests'*. Use the green arrow next to a class or test to run only that one. If imports fail, mark `backend/` as a Sources Root.

**In a terminal:**

| Goal | Command |
|---|---|
| Run every test | `pytest -v` |
| Run one file | `pytest tests/test_file_manager.py -v` |
| Run one class | `pytest tests/test_transaction_processor.py::TestApplyBuy -v` |
| Run one test | `pytest "tests/test_models.py::TestUserHasEnoughCredit::test_exactly_enough_credit" -v` |
| Run tests by name | `pytest -k "apply_refund" -v` |
| Run the path-coverage tests only | `pytest tests/test_transaction_parser.py::TestParsePathCoverage -v` |
| Save results to a file | `pytest -v > results.txt` |

Expected result: **170 passed**.

---

## Testing approach

- **Statement coverage for every method:** each statement and each branch of each method is run by at least one test, including boundary values (for example a balance exactly equal to a price) and every error path.
- **Independent test data:** `helpers.py` builds the fixed-width lines itself and does not use the Back End's `format_cents`, so a formatting bug cannot hide itself.
- **Rejected transactions are checked twice:** each failed-constraint test checks that the correct `ERROR:` line was logged **and** that balances, games and collections did not change.
- **Money is in whole cents** in all tests (1500 means $15.00).
- **Tests were written before the fixes** (Extreme Programming style), which is how the failures below were found.

---

## Path coverage: `TransactionParser.parse`

`parse` was chosen because it has a conditional, a four-way branch, and two places that can raise an error. Its control flow:

1. If the code is not a valid transaction code, raise a fatal error (1 path).
2. Otherwise choose the field widths: user-record, sell, buy or refund (4 branches).
3. For each branch, `_split` may find the line too short, `_build` may find a bad money amount, or the call may succeed (3 outcomes).

**1 + 4 × 3 = 13 paths**, each with its own test in `TestParsePathCoverage`:

| Paths | Case | Test |
|---|---|---|
| 1 | Unknown code | `test_path_1_unknown_code` |
| 2–5 | Each of the 4 branches, line too short | `test_paths_2_to_5_each_branch_too_short` |
| 6–9 | Each of the 4 branches, bad money amount | `test_paths_6_to_9_each_branch_bad_money` |
| 10–13 | Each of the 4 branches, success | `test_paths_10_to_13_each_branch_succeeds` |


---

## Failures found and fixed

The first run against the Phase 4 code gave 14 failures:

| Failing tests | Code responsible | Cause | Fix |
|---|---|---|---|
| 7 × `TestApplyBuy` | `TransactionProcessor.apply_buy` | Stub that only logged a `NOTE` and skipped the transaction | Implemented buy and all its constraints |
| 5 × `TestApplyRefund` | `TransactionProcessor.apply_refund` | Same stub; the no-negative-balance rule was not enforced | Implemented refund with the balance check |
| `TestRun::test_whole_day_end_to_end` | Same two stubs, seen through `BackEnd.run` | Buy and refund had no effect | Fixed by the buy/refund implementation |
| `TestLinesHelper::test_file_that_is_not_text_is_fatal` | `FileManager._lines` | A non-UTF-8 file crashed with `UnicodeDecodeError` instead of a fatal error | Added an `except UnicodeDecodeError` that raises `FatalError` |

After the fixes, all 170 tests pass.

---

