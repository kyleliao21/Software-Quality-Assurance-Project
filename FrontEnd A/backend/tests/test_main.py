"""Unit tests for main.py: main (statement coverage)."""
import runpy
import sys

import pytest

import main as backend_main
from helpers import (END_ACCOUNTS, END_COLLECTION, END_GAMES, END_SESSION, account_line,
                     user_tx_line, write_lines)

# The tests in this file run the main() function of main.py, which is the entry point of the Back End.
def arguments(tmp_path, **overrides):
    """The seven command line arguments (in the order main.py expects), with real input files in tmp_path."""
    files = dict(
        merged=write_lines(tmp_path / "merged.atf", [user_tx_line("01", "cat", "BS", 700), END_SESSION]),
        old_accounts=write_lines(tmp_path / "oa.txt", [account_line("amy", "FS", 100), END_ACCOUNTS]),
        old_games=write_lines(tmp_path / "og.txt", [END_GAMES]),
        old_collection=write_lines(tmp_path / "oc.txt", [END_COLLECTION]),
        new_accounts=str(tmp_path / "na.txt"),
        new_games=str(tmp_path / "ng.txt"),
        new_collection=str(tmp_path / "nc.txt"))
    files.update(overrides)
    return list(files.values())


class TestMain:
    # test that main() returns 1 and prints usage when the wrong number of arguments is given
    def test_wrong_number_of_arguments_prints_usage_and_returns_1(self, capsys):
        assert backend_main.main(["only", "two"]) == 1
        assert "Usage:" in capsys.readouterr().err

    # test no arguments returns 1
    def test_no_arguments_returns_1(self):
        assert backend_main.main([]) == 1

    # test that a good run returns 0 and writes the new files
    def test_good_run_returns_0_and_writes_the_new_files(self, tmp_path):
        assert backend_main.main(arguments(tmp_path)) == 0
        assert "cat" in (tmp_path / "na.txt").read_text()

    # test that constraint errors do not change the exit status (they are only logged)
    def test_constraint_errors_do_not_change_the_exit_status(self, tmp_path, capsys):
        merged = write_lines(tmp_path / "m2.atf", [user_tx_line("01", "amy", "FS", 1), END_SESSION])
        assert backend_main.main(arguments(tmp_path, merged=merged)) == 0
        assert "ERROR: Duplicate username" in capsys.readouterr().out

    # test that a fatal error prints the message and returns 1
    def test_fatal_error_prints_the_message_and_returns_1(self, tmp_path, capsys):
        args = arguments(tmp_path, old_accounts=str(tmp_path / "missing.txt"))
        assert backend_main.main(args) == 1
        assert capsys.readouterr().out.startswith("ERROR: Cannot open file")

    # test that running main.py as a script with no arguments exits with status 1
    def test_script_entry_point_exits_with_the_status_of_main(self):
        """Running `python main.py` with no arguments must exit with status 1.
        runpy runs main.py as if it were started from the command line."""
        saved = sys.argv
        sys.argv = ["main.py"]
        try:
            with pytest.raises(SystemExit) as stop:
                runpy.run_module("main", run_name="__main__")
        finally:
            sys.argv = saved
        assert stop.value.code == 1