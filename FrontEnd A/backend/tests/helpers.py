"""helpers.py
Builders for test data. They create the fixed-width lines of the files WITHOUT using the
Back End's own formatting functions, so a bug in formatting.py cannot hide itself:
if the tests used format_cents() to build their input, a broken format_cents()
would make the input wrong in the same way as the output, and the test would still pass.
"""
import io

from errors import ErrorLog
from file_manager import FileManager
from models import Transaction
from stores import CollectionStore, GameStore, UserStore
from transaction_processor import TransactionProcessor


def money(cents, width):
    """Whole cents -> '000500.00' style text, built independently of formatting.py.
    Example: money(50000, 9) == '000500.00'."""
    # cents // 100 = dollars, cents % 100 = leftover cents (two digits)
    return f"{cents // 100}.{cents % 100:02d}".rjust(width, "0")


# ---- lines of the three master files ----
def account_line(name, user_type, cents):
    """username(15) space type(2) space credit(9)  -> 28 characters"""
    return f"{name:<15} {user_type:<2} {money(cents, 9)}"

def game_line(name, seller, cents):
    """game name(26) space seller(15) space price(6)"""
    return f"{name:<26} {seller:<15} {money(cents, 6)}"

def collection_line(name, owner):
    """game name(26) space owner(15)"""
    return f"{name:<26} {owner:<15}"

# The special last line of each master file
END_ACCOUNTS = f"{'END':<15} {'':<2} {money(0, 9)}"
END_GAMES = f"{'END':<26} {'':<15} {money(0, 6)}"
END_COLLECTION = f"{'END':<26} {'':<15}"


# ---- lines of the merged daily transaction file ----
def user_tx_line(code, name="", user_type="", cents=0):
    """00 / 01 / 02 / 06 records: code username type credit."""
    return f"{code} {name:<15} {user_type:<2} {money(cents, 9)}"

def sell_tx_line(game, seller, cents):
    """03 record: code game seller price."""
    return f"03 {game:<26} {seller:<15} {money(cents, 6)}"

def buy_tx_line(game, seller, buyer, cents):
    """04 record: code game seller buyer price."""
    return f"04 {game:<26} {seller:<15} {buyer:<15} {money(cents, 6)}"

def refund_tx_line(buyer, seller, cents):
    """05 record: code buyer seller credit."""
    return f"05 {buyer:<15} {seller:<15} {money(cents, 9)}"

# The "00" end-of-session record that finishes a merged transaction file
END_SESSION = user_tx_line("00")


# ---- objects ----
def make_tx(code, raw_line="<test transaction>", **fields):
    """A Transaction object built directly (skips the parser, so processor tests
    only test the processor). **fields = username=..., amount=..., etc."""
    return Transaction(code, raw_line, **fields)

def make_processor(users=(), games=(), owned=()):
    """A TransactionProcessor whose stores already hold the given objects.
    Its error log writes into a StringIO (an in-memory fake terminal) so a test can
    read what was logged with stream.getvalue().
    Returns (processor, log_stream)."""
    user_store, game_store, collection_store = UserStore(), GameStore(), CollectionStore()
    user_store.load(list(users))
    game_store.load(list(games))
    collection_store.load(list(owned))
    stream = io.StringIO()
    return TransactionProcessor(user_store, game_store, collection_store, ErrorLog(stream)), stream


# ---- files ----
def write_lines(path, lines):
    """Write a list of lines to a file (one per line) and return the path as text."""
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(path)

def make_manager(tmp_path, accounts=(END_ACCOUNTS,), games=(END_GAMES,),
                 collection=(END_COLLECTION,), transactions=(END_SESSION,)):
    """A FileManager whose four input files are written in tmp_path (a throw-away folder
    pytest gives each test); outputs go to tmp_path/new_accounts.txt, new_games.txt and
    new_collection.txt. Each argument defaults to 'an empty file (just END)'."""
    return FileManager(write_lines(tmp_path / "old_accounts.txt", accounts),
                       write_lines(tmp_path / "old_games.txt", games),
                       write_lines(tmp_path / "old_collection.txt", collection),
                       write_lines(tmp_path / "merged.atf", transactions),
                       str(tmp_path / "new_accounts.txt"),
                       str(tmp_path / "new_games.txt"),
                       str(tmp_path / "new_collection.txt"))