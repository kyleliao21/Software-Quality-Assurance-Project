"""Unit tests for transaction_parser.py.

TransactionParser.parse is the method chosen for path coverage.
Every other method here (__init__, _split, _build, _corrupt) has statement coverage.
"""
import pytest

from errors import FatalError
from helpers import buy_tx_line, refund_tx_line, sell_tx_line, user_tx_line
from models import Transaction
from transaction_parser import TransactionParser

FILE = "merged.atf"


def parser():
    """A fresh parser for each test, so the tests don't share state."""
    return TransactionParser(FILE)


# =====================================================================================
# STATEMENT COVERAGE: parse, _split, _build, _corrupt, __init__
# =====================================================================================
class TestParseStatementCoverage:
    def test_init_remembers_the_file_name(self):
        assert TransactionParser("x.atf").filename == "x.atf"

    # Covers the "user record" branch of parse() (code in ["00", "01", "02", "06"])
    @pytest.mark.parametrize("code", ["00", "01", "02", "06"])
    def test_user_record_codes(self, code):
        line = user_tx_line(code, "alice", "FS", 150050)
        assert parser().parse(line, 1) == Transaction(
            code, line, username="alice", user_type="FS", amount=150050)

    # Covers the "sell" branch of parse() (code == "03")
    def test_sell_record(self):
        line = sell_tx_line("Stardew Valley", "bob", 1500)
        assert parser().parse(line, 1) == Transaction(
            "03", line, game_name="Stardew Valley", seller="bob", amount=1500)

    # Covers the "buy" branch of parse() (code == "04")
    def test_buy_record(self):
        line = buy_tx_line("Hades", "bob", "alice", 2599)
        assert parser().parse(line, 1) == Transaction(
            "04", line, game_name="Hades", seller="bob", buyer="alice", amount=2599)

    # Covers the "refund" branch of parse() (code == "05")
    def test_refund_record(self):
        line = refund_tx_line("alice", "bob", 1000)
        assert parser().parse(line, 1) == Transaction(
            "05", line, buyer="alice", seller="bob", amount=1000)

    # Covers the "unknown code" branch of parse() (code not in ALL_CODES)
    def test_unknown_code_is_fatal(self):
        with pytest.raises(FatalError, match="unknown transaction code '99'"):
            parser().parse("99 whatever", 4)

    # Covers the "line too short" branch of parse() (inside _split)
    def test_short_line_is_fatal(self):
        with pytest.raises(FatalError, match="line too short"):
            parser().parse("01 alice", 2)

    # Covers the "bad money" branch of parse() (inside _build)
    def test_bad_money_is_fatal(self):
        line = user_tx_line("01", "alice", "FS", 0).replace("000000.00", "abcdefghi")
        with pytest.raises(FatalError, match="bad money amount"):
            parser().parse(line, 3)

    # Covers the "good line" branch of parse() (returns a Transaction)
    def test_fatal_message_names_the_line_and_the_file(self):
        with pytest.raises(FatalError) as problem:
            parser().parse("99", 7)
        assert str(problem.value) == ("ERROR: Corrupt transaction file: line 7: unknown "
                                      "transaction code '99' (file: merged.atf)")


class TestSplitStatementCoverage:
    # covers the "line too short" branch of _split (raises FatalError)
    def test_cuts_the_fields_after_the_code(self):
        fields = parser()._split("01 alice           FS 000100.00", [15, 2, 9], 1)
        assert fields == ["alice          ", "FS", "000100.00"]

    # covers the "line too short" branch of _split (raises FatalError)
    def test_line_shorter_than_all_fields_is_fatal(self):
        with pytest.raises(FatalError, match="line too short"):
            parser()._split("01 alice", [15, 2, 9], 1)


class TestBuildStatementCoverage:
    # covers the "bad money" for user record (raises ValueError)
    def test_user_record(self):
        t = parser()._build("01", "raw", ["alice          ", "FS", "000100.00"])
        assert (t.username, t.user_type, t.amount) == ("alice", "FS", 10000)

    # covers the "bad money" for sell record (raises ValueError)
    def test_sell(self):
        t = parser()._build("03", "raw", ["Hades" + " " * 21, "bob            ", "015.50"])
        assert (t.game_name, t.seller, t.amount) == ("Hades", "bob", 1550)

    # covers the "bad money" for buy record (raises ValueError)
    def test_buy(self):
        t = parser()._build("04", "raw", ["Hades" + " " * 21, "bob            ", "amy            ", "009.99"])
        assert (t.game_name, t.seller, t.buyer, t.amount) == ("Hades", "bob", "amy", 999)

    # covers the "bad money" for refund record (raises ValueError)
    def test_refund(self):
        t = parser()._build("05", "raw", ["amy            ", "bob            ", "000010.00"])
        assert (t.buyer, t.seller, t.amount) == ("amy", "bob", 1000)

    # covers the "bad money" branch of _build (raises ValueError)
    def test_bad_money_raises_value_error(self):
        with pytest.raises(ValueError):
            parser()._build("06", "raw", ["amy            ", "FS", "notmoney!"])


class TestCorruptStatementCoverage:
    # covers the _corrupt branch of parse (raises FatalError)
    def test_returns_a_fatal_error_without_raising_it(self):
        error = parser()._corrupt(5, "something")
        assert isinstance(error, FatalError) and "line 5: something" in str(error)


# =====================================================================================
# PATH COVERAGE of TransactionParser.parse
#
# parse() has this control flow:
#     [A] code not in ALL_CODES  (1 path)
#     [B] choose widths: user-record / sell / buy / refund   (4 ways)
#     [C] _split(): line too short 
#     [D] _build(): bad money
#     [E] otherwise return the Transaction
# Paths:  1 (bad code) + 4 branches x 3 outcomes (too short / bad money / OK) = 13
# Statement coverage covers only 6 tests; path coverage does all 13.
# =====================================================================================

GOOD = {
    "user": user_tx_line("01", "alice", "FS", 100),
    "sell": sell_tx_line("Hades", "bob", 1500),
    "buy": buy_tx_line("Hades", "bob", "alice", 1500),
    "refund": refund_tx_line("alice", "bob", 1000),
}

BAD_MONEY = {
    "user": GOOD["user"][:-9] + "abcdefghi",
    "sell": GOOD["sell"][:-6] + "abcdef",
    "buy": GOOD["buy"][:-6] + "abcdef",
    "refund": GOOD["refund"][:-9] + "abcdefghi",
}

TOO_SHORT = {"user": GOOD["user"][:20], "sell": GOOD["sell"][:30],
             "buy": GOOD["buy"][:50], "refund": GOOD["refund"][:25]}


class TestParsePathCoverage:
    # path 1: code not in ALL_CODES
    def test_path_1_unknown_code(self):
        with pytest.raises(FatalError, match="unknown transaction code"):
            parser().parse("77 anything", 1)

    # paths 2-5: each of the four branches, ending in "line too short"
    @pytest.mark.parametrize("kind", ["user", "sell", "buy", "refund"])
    def test_paths_2_to_5_each_branch_too_short(self, kind):
        with pytest.raises(FatalError, match="line too short"):
            parser().parse(TOO_SHORT[kind], 1)

    # paths 6-9: each of the four branches, ending in "bad money amount"
    @pytest.mark.parametrize("kind", ["user", "sell", "buy", "refund"])
    def test_paths_6_to_9_each_branch_bad_money(self, kind):
        with pytest.raises(FatalError, match="bad money amount"):
            parser().parse(BAD_MONEY[kind], 1)

    # paths 10-13: each of the four branches, ending in a successful return
    @pytest.mark.parametrize("kind, code", [("user", "01"), ("sell", "03"),
                                            ("buy", "04"), ("refund", "05")])
    def test_paths_10_to_13_each_branch_succeeds(self, kind, code):
        result = parser().parse(GOOD[kind], 1)
        assert isinstance(result, Transaction) and result.code == code