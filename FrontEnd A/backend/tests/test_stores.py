"""Unit tests for stores.py: every method of UserStore, GameStore and CollectionStore (statement coverage)."""
from models import Game, OwnedGame, User
from stores import CollectionStore, GameStore, UserStore


class TestUserStore:
    # helper method to make a store with two users
    def make(self):
        """A store holding amy and bob (a plain helper method, not a test)."""
        store = UserStore()
        store.load([User("amy", "FS", 100), User("bob", "SS", 200)])
        return store

    # new store is empty
    def test_new_store_is_empty(self):                      
        assert UserStore().all() == []

    # load() replaces the old contents
    def test_load_replaces_the_old_contents(self):          
        store = self.make()
        store.load([User("cat", "BS", 5)])
        assert [u.username for u in store.all()] == ["cat"]

    # find() returns the user object if it exists, None if not
    def test_find_existing_user(self):                      
        assert self.make().find("bob").credit == 200

    # find() returns None if the user does not exist
    def test_find_missing_user_is_none(self):               
        assert self.make().find("zed") is None

    # exists() returns True if the user exists, False if not
    def test_exists(self):                                  
        store = self.make()
        assert store.exists("amy") is True and store.exists("zed") is False

    # add() adds a new user to the store
    def test_add(self):                                     
        store = self.make()
        store.add(User("cat", "BS", 5))
        assert store.exists("cat")

    # remove() removes an existing user, does nothing if the user does not exist
    def test_remove_existing_user(self):                    
        store = self.make()
        store.remove("amy")
        assert not store.exists("amy") and store.exists("bob")

    # remove() does nothing if the user does not exist
    def test_remove_missing_user_does_nothing(self):        
        store = self.make()
        store.remove("zed")
        assert len(store.all()) == 2

    # all() returns a copy of the list, so clearing it does not empty the store
    def test_all_keeps_the_loaded_order(self):              
        assert [u.username for u in self.make().all()] == ["amy", "bob"]


class TestGameStore:
    # helper method to make a store with three games
    def make(self):
        """A store with two games by amy and one by bob."""
        store = GameStore()
        store.load([Game("Hades", "amy", 1500), Game("Portal", "bob", 999), Game("Celeste", "amy", 500)])
        return store

    # new store is empty
    def test_new_store_is_empty(self):
        assert GameStore().all() == []

    # load() replaces the old contents
    def test_load_replaces_the_old_contents(self):
        store = self.make()
        store.load([Game("Tetris", "cat", 100)])
        assert [g.name for g in store.all()] == ["Tetris"]

    # find() returns the game object if it exists, None if not
    def test_find_existing_and_missing(self):
        store = self.make()
        assert store.find("Hades").seller == "amy" and store.find("Nope") is None

    # exists() returns True if the game exists, False if not
    def test_exists(self):
        store = self.make()
        assert store.exists("Portal") is True and store.exists("Nope") is False

    # add() adds a new game to the store
    def test_add(self):
        store = self.make()
        store.add(Game("Tetris", "cat", 100))
        assert store.exists("Tetris")

    # remove() removes an existing game, does nothing if the game does not exist
    def test_remove_by_seller_removes_only_that_sellers_games(self):
        store = self.make()
        store.remove_by_seller("amy")            
        assert [g.name for g in store.all()] == ["Portal"]

    # remove() does nothing if the seller has no games
    def test_remove_by_seller_with_no_games_changes_nothing(self):
        store = self.make()
        store.remove_by_seller("zed")
        assert len(store.all()) == 3

    # all() returns a copy of the list, so clearing it does not empty the store
    def test_all_keeps_the_loaded_order(self):
        assert [g.name for g in self.make().all()] == ["Hades", "Portal", "Celeste"]


class TestCollectionStore:
    # helper method to make a store with three owned games
    def make(self):
        """amy owns Hades and Portal; bob owns Hades."""
        store = CollectionStore()
        store.load([OwnedGame("Hades", "amy"), OwnedGame("Portal", "amy"), OwnedGame("Hades", "bob")])
        return store

    # new store is empty
    def test_new_store_is_empty(self):
        assert CollectionStore().all() == []

    # load() replaces the old contents
    def test_load_copies_the_list(self):
        # changing the original list afterwards must not change the store
        entries = [OwnedGame("Hades", "amy")]
        store = CollectionStore()
        store.load(entries)
        entries.append(OwnedGame("Portal", "amy"))
        assert len(store.all()) == 1

    # owns() returns True if the owner owns the game, False if not
    def test_owns_true_when_owner_and_game_match(self):
        assert self.make().owns("bob", "Hades") is True

    # owns() returns False if the owner does not own the game
    def test_owns_false_for_other_owner(self):
        assert self.make().owns("bob", "Portal") is False

    # owns() returns False if the game is not owned by anyone
    def test_owns_false_for_other_game(self):
        assert self.make().owns("amy", "Celeste") is False

    # add() adds a new owned game to the store
    def test_add(self):
        store = self.make()
        store.add("bob", "Portal")
        assert store.owns("bob", "Portal")

    # remove_by_owner() removes all games owned by that owner
    def test_remove_by_owner_removes_only_that_owners_entries(self):
        store = self.make()
        store.remove_by_owner("amy")
        assert store.all() == [OwnedGame("Hades", "bob")]

    # remove_by_owner() does nothing if the owner has no entries
    def test_remove_by_owner_with_no_entries_changes_nothing(self):
        store = self.make()
        store.remove_by_owner("zed")
        assert len(store.all()) == 3

    # all() returns a copy of the list, so clearing it does not empty the store
    def test_all_returns_a_copy(self):
        # clearing the returned list must not empty the store
        store = self.make()
        store.all().clear()
        assert len(store.all()) == 3