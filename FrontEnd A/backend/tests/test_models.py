"""Unit tests for models.py: User.has_enough_credit (statement coverage)."""
from models import User


class TestUserHasEnoughCredit:
    # Boundary testing: 999 / 1000 / 1001 against a balance of 1000
    def test_more_credit_than_needed(self):
        assert User("a", "FS", 1000).has_enough_credit(999) is True

    def test_exactly_enough_credit(self):
        assert User("a", "FS", 1000).has_enough_credit(1000) is True

    def test_not_enough_credit(self):
        assert User("a", "FS", 1000).has_enough_credit(1001) is False