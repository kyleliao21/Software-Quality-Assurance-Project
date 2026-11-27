"""Unit tests for back_end.py: BackEnd.__init__, run, _load_old_files, _apply_transactions,
_write_new_files (statement coverage)."""
import io

import pytest

from back_end import BackEnd
from errors import ErrorLog, FatalError
from helpers import (END_ACCOUNTS, END_COLLECTION, END_GAMES, END_SESSION, account_line,
                     buy_tx_line, collection_line, game_line, make_manager, refund_tx_line,
                     sell_tx_line, user_tx_line)
from models import Game, OwnedGame, User
from stores import CollectionStore, GameStore, UserStore


class TestInit:
    # test that BackEnd.__init__() creates empty stores and a processor sharing them
    def test_creates_empty_stores_and_a_processor_sharing_them(self, tmp_path):
        be = BackEnd(make_manager(tmp_path))
        assert isinstance(be.users, UserStore) and isinstance(be.games, GameStore)
        assert isinstance(be.collection, CollectionStore)
        assert be.processor.users is be.users and be.processor.games is be.games
        assert be.processor.collection is be.collection

    # test that BackEnd.__init__() uses a default ErrorLog if none is given, and uses the one it is given
    def test_uses_a_default_error_log(self, tmp_path):
        assert isinstance(BackEnd(make_manager(tmp_path)).error_log, ErrorLog)

    # test that BackEnd.__init__() uses the ErrorLog it is given
    def test_uses_the_error_log_it_is_given(self, tmp_path):
        log = ErrorLog(io.StringIO())
        be = BackEnd(make_manager(tmp_path), log)
        assert be.error_log is log and be.processor.error_log is log


class TestLoadOldFiles:
    # test that _load_old_files() fills the three stores with the contents of the old files
    def test_fills_the_three_stores(self, tmp_path):
        be = BackEnd(make_manager(
            tmp_path,
            accounts=[account_line("amy", "FS", 100), END_ACCOUNTS],
            games=[game_line("Hades", "amy", 1500), END_GAMES],
            collection=[collection_line("Hades", "bob"), END_COLLECTION]))
        be._load_old_files()
        assert be.users.all() == [User("amy", "FS", 100)]
        assert be.games.all() == [Game("Hades", "amy", 1500)]
        assert be.collection.all() == [OwnedGame("Hades", "bob")]


class TestApplyTransactions:
    # test that _apply_transactions() applies every transaction in order
    def test_applies_every_transaction_in_order(self, tmp_path):
        be = BackEnd(make_manager(tmp_path, transactions=[
            user_tx_line("01", "amy", "FS", 5000), user_tx_line("06", "amy", "FS", 1000),
            user_tx_line("02", "amy", "FS", 0), user_tx_line("01", "amy", "SS", 1), END_SESSION]),
            ErrorLog(io.StringIO()))
        be._apply_transactions()
        assert be.users.find("amy") == User("amy", "SS", 1)         


class TestWriteNewFiles:
    # test that _write_new_files() writes the three stores to the three new files
    def test_writes_the_three_new_files(self, tmp_path):
        be = BackEnd(make_manager(tmp_path))
        be.users.add(User("amy", "FS", 100))
        be.games.add(Game("Hades", "amy", 1500))
        be.collection.add("amy", "Hades")
        be._write_new_files()
        assert (tmp_path / "new_accounts.txt").read_text().startswith("amy")
        assert (tmp_path / "new_games.txt").read_text().startswith("Hades")
        assert (tmp_path / "new_collection.txt").read_text().startswith("Hades")


class TestRun:
    # test that run() does the whole batch update, including writing the new files
    def test_whole_day_end_to_end(self, tmp_path):
        """One realistic day: 3 good transactions and 3 that break a constraint."""
        log = io.StringIO()
        fm = make_manager(
            tmp_path,
            accounts=[account_line("amy", "FS", 5000), account_line("bob", "SS", 1000), END_ACCOUNTS],
            games=[game_line("Hades", "bob", 1500), END_GAMES],
            collection=[END_COLLECTION],
            transactions=[
                buy_tx_line("Hades", "bob", "amy", 1500),          
                buy_tx_line("Hades", "bob", "amy", 1500),          
                sell_tx_line("Celeste", "bob", 500),               
                user_tx_line("01", "bob", "FS", 0),                
                refund_tx_line("amy", "bob", 1000),                
                refund_tx_line("amy", "bob", 999999),              
                END_SESSION])
        BackEnd(fm, ErrorLog(log)).run()

        # check the three new files and the log of constraint errors
        assert (tmp_path / "new_accounts.txt").read_text() == (
            "amy             FS 000045.00\n"
            "bob             SS 000015.00\n"
            "END                000000.00\n")
        assert (tmp_path / "new_games.txt").read_text() == (
            f"{'Hades':<26} {'bob':<15} 015.00\n"
            f"{'Celeste':<26} {'bob':<15} 005.00\n"
            f"{'END':<26} {'':<15} 000.00\n")
        assert (tmp_path / "new_collection.txt").read_text() == (
            f"{'Hades':<26} {'amy':<15}\n"
            f"{'END':<26} {'':<15}\n")
        errors = log.getvalue().splitlines()
        assert [e.split(":")[1].strip() for e in errors] == [
            "Already owned", "Duplicate username", "Insufficient credit"]

    # test that a corrupt input file raises a FatalError and no output files are written
    def test_corrupt_input_is_fatal_and_no_output_is_written(self, tmp_path):
        fm = make_manager(tmp_path, accounts=["bob             SS notmoney!", END_ACCOUNTS])
        with pytest.raises(FatalError):
            BackEnd(fm, ErrorLog(io.StringIO())).run()
        assert not (tmp_path / "new_accounts.txt").exists()