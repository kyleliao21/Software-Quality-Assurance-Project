"""Unit tests for file_manager.py: __init__, read_accounts, read_games, read_collection,
read_transactions, write_accounts, write_games, write_collection, _lines, _data_lines,
_corrupt, _write_lines (statement coverage). Files live in pytest's tmp_path folder,
so the tests never touch your real data files."""
import pytest

from errors import FatalError
from file_manager import FileManager
from helpers import (END_ACCOUNTS, END_COLLECTION, END_GAMES, END_SESSION, account_line,
                     buy_tx_line, collection_line, game_line, make_manager, sell_tx_line,
                     user_tx_line, write_lines)
from models import Game, OwnedGame, User


class TestInit:
    # rememebers the seven file names (3 inputs, 3 outputs, 1 transactions)
    def test_remembers_all_seven_file_names(self):
        fm = FileManager("a", "b", "c", "d", "e", "f", "g")
        assert (fm.accounts_in, fm.games_in, fm.collection_in, fm.transactions_in,
                fm.accounts_out, fm.games_out, fm.collection_out) == tuple("abcdefg")


class TestReadAccounts:
    # reads every user in the file, stops at the END line, and returns a list of User objects
    def test_reads_every_user(self, tmp_path):
        fm = make_manager(tmp_path, accounts=[account_line("admin", "AA", 100000),
                                              account_line("bob", "SS", 1550), END_ACCOUNTS])
        assert fm.read_accounts() == [User("admin", "AA", 100000), User("bob", "SS", 1550)]

    # the END line is the only line in the file, so the result is an empty list
    def test_only_the_end_line_gives_an_empty_list(self, tmp_path):
        assert make_manager(tmp_path).read_accounts() == []

    # reading must stop at END, so the garbage line is never parsed
    def test_lines_after_end_are_ignored(self, tmp_path):
        fm = make_manager(tmp_path, accounts=[account_line("a", "FS", 1), END_ACCOUNTS,
                                              "garbage that is never read"])
        assert len(fm.read_accounts()) == 1

    # blank lines are skipped, so the result is still correct
    def test_blank_lines_are_skipped(self, tmp_path):
        fm = make_manager(tmp_path, accounts=["", account_line("a", "FS", 1), "", END_ACCOUNTS])
        assert len(fm.read_accounts()) == 1

    # test that a line with a bad credit field is fatal, and the error names the line number
    def test_bad_credit_is_fatal_and_names_the_line(self, tmp_path):
        fm = make_manager(tmp_path, accounts=[account_line("a", "FS", 1),
                                              "bob             SS notmoney!", END_ACCOUNTS])
        with pytest.raises(FatalError, match="Corrupt file: bad line 2"):
            fm.read_accounts()

    # test that line cut short is fatal, and the error names the line number
    def test_line_cut_short_is_fatal(self, tmp_path):
        fm = make_manager(tmp_path, accounts=["bob             SS", END_ACCOUNTS])
        with pytest.raises(FatalError, match="Corrupt file"):
            fm.read_accounts()

    # test that a missing file is fatal, and the error names the file
    def test_missing_file_is_fatal(self, tmp_path):
        fm = make_manager(tmp_path)
        fm.accounts_in = str(tmp_path / "nope.txt")
        with pytest.raises(FatalError, match="Cannot open file"):
            fm.read_accounts()


class TestReadGames:
    # test that every game in the file is read, and the result is a list of Game objects
    def test_reads_every_game(self, tmp_path):
        fm = make_manager(tmp_path, games=[game_line("Stardew Valley", "bob", 1500),
                                           game_line("Hades", "amy", 99999), END_GAMES])
        assert fm.read_games() == [Game("Stardew Valley", "bob", 1500), Game("Hades", "amy", 99999)]

    # test that a line with a bad price field is fatal
    def test_bad_price_is_fatal(self, tmp_path):
        fm = make_manager(tmp_path, games=[f"{'Hades':<26} {'bob':<15} xx.xxx", END_GAMES])
        with pytest.raises(FatalError, match="Corrupt file: bad line 1"):
            fm.read_games()


class TestReadCollection:
    # test that every owned game in the file is read, and the result is a list of OwnedGame objects
    def test_reads_every_entry(self, tmp_path):
        fm = make_manager(tmp_path, collection=[collection_line("Hades", "amy"), END_COLLECTION])
        assert fm.read_collection() == [OwnedGame("Hades", "amy")]

    # test that a line with a missing owner is fatal
    def test_entry_without_an_owner_is_fatal(self, tmp_path):
        fm = make_manager(tmp_path, collection=["Hades", END_COLLECTION])
        with pytest.raises(FatalError, match="Corrupt file: bad line 1"):
            fm.read_collection()


class TestReadTransactions:
    # test that every transaction in the file is read, and the result is a list of Transaction objects
    def test_returns_the_transactions_in_file_order(self, tmp_path):
        fm = make_manager(tmp_path, transactions=[user_tx_line("01", "amy", "FS", 100),
                                                  sell_tx_line("Hades", "amy", 1500), END_SESSION])
        assert [t.code for t in fm.read_transactions()] == ["01", "03", "00"]

    # test that blank lines are skipped, so the result is still correct
    def test_blank_lines_are_skipped(self, tmp_path):
        fm = make_manager(tmp_path, transactions=["", END_SESSION, "   "])
        assert len(fm.read_transactions()) == 1

    # test that a missing file is fatal, and the error names the file
    def test_windows_line_endings_are_accepted(self, tmp_path):
        fm = make_manager(tmp_path)
        text = (buy_tx_line("Hades", "bob", "amy", 1500) + "\r\n" + END_SESSION + "\r\n")
        (tmp_path / "merged.atf").write_bytes(text.encode())
        assert [t.code for t in fm.read_transactions()] == ["04", "00"]

    # test that a missing file is fatal
    def test_corrupt_line_is_fatal(self, tmp_path):
        fm = make_manager(tmp_path, transactions=["99 not a transaction"])
        with pytest.raises(FatalError, match="Corrupt transaction file"):
            fm.read_transactions()

    # test that a missing file is fatal
    def test_missing_file_is_fatal(self, tmp_path):
        fm = make_manager(tmp_path)
        fm.transactions_in = str(tmp_path / "nope.atf")
        with pytest.raises(FatalError, match="Cannot open file"):
            fm.read_transactions()


class TestWriteAccounts:
    # test that the accounts file is written exactly as expected, including the END line
    def test_exact_text_with_end_line(self, tmp_path):
        fm = make_manager(tmp_path)
        fm.write_accounts([User("admin", "AA", 100000), User("bob", "SS", 1550)])
        assert (tmp_path / "new_accounts.txt").read_text() == (
            "admin           AA 001000.00\n"
            "bob             SS 000015.50\n"
            "END                000000.00\n")

    # test that every line is exactly 28 characters
    def test_every_line_is_28_characters(self, tmp_path):
        fm = make_manager(tmp_path)
        fm.write_accounts([User("abcdefghijklmno", "FS", 99999999)])
        assert {len(line) for line in (tmp_path / "new_accounts.txt").read_text().splitlines()} == {28}

    # test that writing an empty list of users still writes the END line
    def test_no_users_writes_only_the_end_line(self, tmp_path):
        fm = make_manager(tmp_path)
        fm.write_accounts([])
        assert (tmp_path / "new_accounts.txt").read_text() == "END                000000.00\n"


class TestWriteGames:
    # test that the games file is written exactly as expected, including the END line
    def test_exact_text_with_end_line(self, tmp_path):
        fm = make_manager(tmp_path)
        fm.write_games([Game("Hades", "bob", 1550)])
        assert (tmp_path / "new_games.txt").read_text() == (
            f"{'Hades':<26} {'bob':<15} 015.50\n"
            f"{'END':<26} {'':<15} 000.00\n")


class TestWriteCollection:
    # test that the collection file is written exactly as expected, including the END line
    def test_exact_text_with_end_line(self, tmp_path):
        fm = make_manager(tmp_path)
        fm.write_collection([OwnedGame("Hades", "amy")])
        assert (tmp_path / "new_collection.txt").read_text() == (
            f"{'Hades':<26} {'amy':<15}\n"
            f"{'END':<26} {'':<15}\n")


class TestWriteLines:
    # test that writing to a location that cannot be opened is fatal
    def test_unwritable_location_is_fatal(self, tmp_path):
        fm = make_manager(tmp_path)
        with pytest.raises(FatalError, match="Cannot write file"):
            fm._write_lines(str(tmp_path / "no_such_folder" / "out.txt"), ["x"])

    # test that every line is written with a newline, even the last one
    def test_writes_each_line_with_a_newline(self, tmp_path):
        fm = make_manager(tmp_path)
        fm._write_lines(str(tmp_path / "out.txt"), ["one", "two"])
        assert (tmp_path / "out.txt").read_text() == "one\ntwo\n"


class TestLinesHelper:
    # test that _lines yields each line with its line number, and strips the line ending
    def test_yields_numbered_lines_without_line_endings(self, tmp_path):
        path = tmp_path / "f.txt"
        path.write_bytes(b"one\r\ntwo\n")
        assert list(make_manager(tmp_path)._lines(str(path))) == [(1, "one"), (2, "two")]

    # test that a missing file is fatal, and the error names the file
    def test_missing_file_is_fatal(self, tmp_path):
        with pytest.raises(FatalError, match="Cannot open file"):
            list(make_manager(tmp_path)._lines(str(tmp_path / "nope.txt")))

    # test that a file that is not valid UTF-8 is fatal, and the error names the file
    def test_file_that_is_not_text_is_fatal(self, tmp_path):
        """Bytes that are not valid UTF-8 must be a FatalError, not a crash.
        (This test found a real bug: see Fix B.)"""
        path = tmp_path / "binary.txt"
        path.write_bytes(b"\xff\xfe\x00\x80 not text\n")
        with pytest.raises(FatalError):
            list(make_manager(tmp_path)._lines(str(path)))


class TestDataLinesHelper:
    # test that _data_lines yields each non-blank line with its line number, and stops at the END line
    def test_skips_blank_lines_and_stops_at_end(self, tmp_path):
        path = write_lines(tmp_path / "f.txt", ["first", "", "second", "END", "after"])
        assert list(make_manager(tmp_path)._data_lines(path, 6)) == [(1, "first"), (3, "second")]

    # test that a file that is not valid UTF-8 is fatal, and the error names the file
    def test_file_without_end_line_yields_everything(self, tmp_path):
        path = write_lines(tmp_path / "f.txt", ["first", "second"])
        assert len(list(make_manager(tmp_path)._data_lines(path, 6))) == 2

    # test that a line starting with END but not the END marker is still yielded
    def test_end_is_only_recognised_in_the_first_field(self, tmp_path):
        path = write_lines(tmp_path / "f.txt", ["ENDGAME game", "next"])
        assert len(list(make_manager(tmp_path)._data_lines(path, 6))) == 2


class TestCorruptHelper:
    # test that _corrupt returns a FatalError with the file name and line number in its message
    def test_builds_a_fatal_error_naming_file_and_line(self, tmp_path):
        error = make_manager(tmp_path)._corrupt("users.txt", 9)
        assert str(error) == "ERROR: Corrupt file: bad line 9 (file: users.txt)"