"""Unit tests for transaction_processor.py: __init__, process, apply_end_of_session,
apply_create, apply_delete, apply_sell, apply_add_credit, apply_buy, apply_refund
(statement coverage)."""
import pytest

from constants import (CODE_ADD_CREDIT, CODE_BUY, CODE_CREATE, CODE_DELETE,
                       CODE_END_OF_SESSION, CODE_REFUND, CODE_SELL)
from helpers import make_processor, make_tx
from models import Game, OwnedGame, User


class TestInitAndProcess:
    # test that __init__ and process() set up the stores and the error log correctly
    def test_init_keeps_the_stores_and_the_log(self):
        processor, _ = make_processor()
        assert processor.users is not None and processor.games is not None
        assert processor.collection is not None and processor.error_log is not None

    # test that process() calls the right handler for each transaction code
    def test_handler_table_has_every_transaction_code(self):
        processor, _ = make_processor()
        assert set(processor._handlers) == {CODE_END_OF_SESSION, CODE_CREATE, CODE_DELETE,
                                            CODE_SELL, CODE_BUY, CODE_REFUND, CODE_ADD_CREDIT}

    @pytest.mark.parametrize("code, handler", [
        (CODE_END_OF_SESSION, "apply_end_of_session"), (CODE_CREATE, "apply_create"),
        (CODE_DELETE, "apply_delete"), (CODE_SELL, "apply_sell"), (CODE_BUY, "apply_buy"),
        (CODE_REFUND, "apply_refund"), (CODE_ADD_CREDIT, "apply_add_credit")])
    def test_process_calls_the_handler_for_the_code(self, code, handler):
        processor, _ = make_processor()
        calls = []
        processor._handlers[code] = lambda transaction: calls.append(transaction)
        transaction = make_tx(code)
        processor.process(transaction)
        assert calls == [transaction]

    # test that process() really applies the transaction (not just calls the handler)
    def test_process_really_applies_the_transaction(self):
        processor, _ = make_processor()
        processor.process(make_tx(CODE_CREATE, username="amy", user_type="FS", amount=500))
        assert processor.users.find("amy").credit == 500


class TestApplyEndOfSession:
    # test that apply_end_of_session() does nothing and logs nothing
    def test_changes_nothing_and_logs_nothing(self):
        processor, log = make_processor(users=[User("amy", "FS", 100)])
        processor.apply_end_of_session(make_tx(CODE_END_OF_SESSION))
        assert processor.users.all() == [User("amy", "FS", 100)] and log.getvalue() == ""


class TestApplyCreate:
    # test that apply_create() adds a new user with the given type and credit
    def test_adds_the_user_with_type_and_credit(self):
        processor, log = make_processor()
        processor.apply_create(make_tx(CODE_CREATE, username="amy", user_type="SS", amount=2500))
        assert processor.users.find("amy") == User("amy", "SS", 2500) and log.getvalue() == ""

    # test that apply_create() does not add a user with a duplicate username, and logs an error
    def test_duplicate_username_is_a_logged_constraint_error(self):
        processor, log = make_processor(users=[User("amy", "FS", 100)])
        processor.apply_create(make_tx(CODE_CREATE, raw_line="01 amy", username="amy",
                                       user_type="AA", amount=999))
        assert processor.users.find("amy") == User("amy", "FS", 100)     
        assert log.getvalue().startswith("ERROR: Duplicate username")
        assert "(transaction: 01 amy)" in log.getvalue()                 


class TestApplyDelete:
    # test that apply_delete() removes the user and all their games for sale and in their collection
    def test_removes_user_games_for_sale_and_collection(self):
        processor, log = make_processor(
            users=[User("amy", "FS", 100), User("bob", "FS", 100)],
            games=[Game("Hades", "amy", 1500), Game("Portal", "bob", 900)],
            owned=[OwnedGame("Portal", "amy"), OwnedGame("Portal", "bob")])
        processor.apply_delete(make_tx(CODE_DELETE, username="amy"))
        assert not processor.users.exists("amy") and processor.users.exists("bob")
        assert [g.name for g in processor.games.all()] == ["Portal"]          
        assert processor.collection.all() == [OwnedGame("Portal", "bob")]     
        assert log.getvalue() == ""

    # test that apply_delete() does not remove a user that does not exist, and logs an error
    def test_unknown_user_is_a_logged_constraint_error(self):
        processor, log = make_processor(users=[User("bob", "FS", 100)])
        processor.apply_delete(make_tx(CODE_DELETE, username="zed"))
        assert processor.users.exists("bob")
        assert log.getvalue().startswith("ERROR: Unknown user")


class TestApplySell:
    # test that apply_sell() adds the game for sale with the given seller and price
    def test_puts_the_game_up_for_sale(self):
        processor, log = make_processor(users=[User("bob", "SS", 0)])
        processor.apply_sell(make_tx(CODE_SELL, game_name="Hades", seller="bob", amount=1500))
        assert processor.games.find("Hades") == Game("Hades", "bob", 1500) and log.getvalue() == ""

    # test that apply_sell() does not add a game with a duplicate name, and logs an error
    def test_unknown_seller_is_a_logged_constraint_error(self):
        processor, log = make_processor()
        processor.apply_sell(make_tx(CODE_SELL, game_name="Hades", seller="ghost", amount=1500))
        assert not processor.games.exists("Hades")
        assert log.getvalue().startswith("ERROR: Unknown user")

    # test that apply_sell() does not add a game with a duplicate name, and logs an error
    def test_duplicate_game_name_is_a_logged_constraint_error(self):
        processor, log = make_processor(users=[User("bob", "SS", 0), User("amy", "FS", 0)],
                                        games=[Game("Hades", "bob", 1500)])
        processor.apply_sell(make_tx(CODE_SELL, game_name="Hades", seller="amy", amount=100))
        assert processor.games.find("Hades").seller == "bob"
        assert log.getvalue().startswith("ERROR: Duplicate game")


class TestApplyAddCredit:
    # test that apply_add_credit() adds the given amount to the user's credit
    def test_adds_to_the_balance(self):
        processor, log = make_processor(users=[User("amy", "FS", 1000)])
        processor.apply_add_credit(make_tx(CODE_ADD_CREDIT, username="amy", amount=550))
        assert processor.users.find("amy").credit == 1550 and log.getvalue() == ""

    # test that apply_add_credit() does not add credit to a user that does not exist, and logs an error
    def test_unknown_user_is_a_logged_constraint_error(self):
        processor, log = make_processor()
        processor.apply_add_credit(make_tx(CODE_ADD_CREDIT, username="zed", amount=550))
        assert log.getvalue().startswith("ERROR: Unknown user")


class TestApplyBuy:
    # players() returns a dict of users and games for the buy tests
    def players(self):
        return dict(users=[User("amy", "FS", 5000), User("bob", "SS", 100)],
                    games=[Game("Hades", "bob", 1500)])

    # buy() returns a valid buy transaction
    def buy(self, **overrides):
        """A valid buy transaction; pass e.g. buyer="ghost" to break one field."""
        fields = dict(game_name="Hades", seller="bob", buyer="amy", amount=1500)
        fields.update(overrides)
        return make_tx(CODE_BUY, raw_line="04 buy line", **fields)

    # test that apply_buy() moves the money from buyer to seller and adds the game to the buyer's collection
    def test_successful_buy_moves_money_and_adds_the_game(self):
        processor, log = make_processor(**self.players())
        processor.apply_buy(self.buy())
        assert processor.users.find("amy").credit == 3500      
        assert processor.users.find("bob").credit == 1600
        assert processor.collection.owns("amy", "Hades")
        assert log.getvalue() == ""

    # test that apply_buy() does not remove the game from the store (it stays for sale)
    def test_game_stays_for_sale_after_a_buy(self):
        processor, _ = make_processor(**self.players())
        processor.apply_buy(self.buy())
        assert processor.games.exists("Hades")

    # test that apply_buy() does not allow a buyer with exactly enough credit to go negative
    def test_buyer_with_exactly_enough_credit_ends_at_zero(self):
        processor, log = make_processor(users=[User("amy", "FS", 1500), User("bob", "SS", 0)],
                                        games=[Game("Hades", "bob", 1500)])
        processor.apply_buy(self.buy())
        assert processor.users.find("amy").credit == 0 and log.getvalue() == ""

    # test that apply_buy() does not allow a buyer with insufficient credit to go negative
    def test_unknown_buyer_is_a_logged_constraint_error(self):
        processor, log = make_processor(**self.players())
        processor.apply_buy(self.buy(buyer="ghost"))
        assert log.getvalue().startswith("ERROR: Unknown user")
        assert processor.users.find("bob").credit == 100

    # test that apply_buy() does not allow a seller that does not exist
    def test_unknown_game_is_a_logged_constraint_error(self):
        processor, log = make_processor(**self.players())
        processor.apply_buy(self.buy(game_name="Nope"))
        assert log.getvalue().startswith("ERROR: Unknown game")
        assert processor.users.find("amy").credit == 5000

    # test that apply_buy() does not allow a seller that does not exist
    def test_game_sold_by_someone_else_is_a_logged_constraint_error(self):
        processor, log = make_processor(**self.players())
        processor.apply_buy(self.buy(seller="amy"))
        assert log.getvalue().startswith("ERROR: Unknown game")
        assert not processor.collection.owns("amy", "Hades")

    # test that apply_buy() does not allow a buyer to buy a game they already own
    def test_game_already_owned_is_a_logged_constraint_error(self):
        processor, log = make_processor(owned=[OwnedGame("Hades", "amy")], **self.players())
        processor.apply_buy(self.buy())
        assert log.getvalue().startswith("ERROR: Already owned")
        assert processor.users.find("amy").credit == 5000

    # test that apply_buy() does not allow a buyer with insufficient credit to go negative
    def test_not_enough_credit_is_a_logged_constraint_error(self):
        processor, log = make_processor(users=[User("amy", "FS", 1499), User("bob", "SS", 100)],
                                        games=[Game("Hades", "bob", 1500)])
        processor.apply_buy(self.buy())
        assert log.getvalue().startswith("ERROR: Insufficient credit")
        assert processor.users.find("amy").credit == 1499
        assert processor.users.find("bob").credit == 100
        assert not processor.collection.owns("amy", "Hades")


class TestApplyRefund:
    # players() returns a dict of users for the refund tests
    def players(self):
        return dict(users=[User("amy", "FS", 100), User("bob", "SS", 5000)])

    # refund() returns a valid refund transaction
    def refund(self, **overrides):
        """A valid refund transaction; pass e.g. seller="ghost" to break one field."""
        fields = dict(buyer="amy", seller="bob", amount=1500)
        fields.update(overrides)
        return make_tx(CODE_REFUND, raw_line="05 refund line", **fields)

    # test that apply_refund() moves the money from seller to buyer
    def test_successful_refund_moves_credit_from_seller_to_buyer(self):
        processor, log = make_processor(**self.players())
        processor.apply_refund(self.refund())
        assert processor.users.find("amy").credit == 1600      
        assert processor.users.find("bob").credit == 3500
        assert log.getvalue() == ""

    # test that apply_refund() does not allow a seller with exactly enough credit to go negative
    def test_seller_with_exactly_enough_credit_ends_at_zero(self):
        processor, log = make_processor(users=[User("amy", "FS", 0), User("bob", "SS", 1500)])
        processor.apply_refund(self.refund())
        assert processor.users.find("bob").credit == 0 and log.getvalue() == ""

    # test that apply_refund() does not allow a seller with insufficient credit to go negative
    def test_unknown_buyer_is_a_logged_constraint_error(self):
        processor, log = make_processor(**self.players())
        processor.apply_refund(self.refund(buyer="ghost"))
        assert log.getvalue().startswith("ERROR: Unknown user")
        assert processor.users.find("bob").credit == 5000

    # test that apply_refund() does not allow a seller that does not exist
    def test_unknown_seller_is_a_logged_constraint_error(self):
        processor, log = make_processor(**self.players())
        processor.apply_refund(self.refund(seller="ghost"))
        assert log.getvalue().startswith("ERROR: Unknown user")
        assert processor.users.find("amy").credit == 100

    # test that apply_refund() does not allow a seller with insufficient credit to go negative
    def test_seller_without_enough_credit_is_a_logged_constraint_error(self):
        processor, log = make_processor(users=[User("amy", "FS", 100), User("bob", "SS", 1499)])
        processor.apply_refund(self.refund())
        assert log.getvalue().startswith("ERROR: Insufficient credit")
        assert processor.users.find("bob").credit == 1499                
        assert processor.users.find("amy").credit == 100