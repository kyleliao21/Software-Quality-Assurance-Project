"""Unit tests for errors.py: FatalError, ErrorLog.constraint_error, ErrorLog.notice, fatal_message (statement coverage)."""
import io

from errors import ErrorLog, FatalError, fatal_message
from helpers import make_tx


class TestErrorLog:
    def test_default_stream_is_the_terminal(self, capsys):
        # capsys is a pytest fixture that captures everything printed to the terminal
        ErrorLog().notice("hello")
        assert capsys.readouterr().out == "NOTE: hello\n"

    def test_constraint_error_has_type_description_and_transaction(self):
        stream = io.StringIO()
        ErrorLog(stream).constraint_error("Duplicate username", "user 'bob' already exists",
                                          make_tx("01", raw_line="01 bob   \n"))
        # trailing spaces/newline of raw_line are stripped by rstrip() in the code
        assert stream.getvalue() == ("ERROR: Duplicate username: user 'bob' already exists "
                                     "(transaction: 01 bob)\n")

    def test_constraint_error_starts_with_error(self):
        # Contraint errors are logged as "ERROR: <message>" so the Front End can detect them
        stream = io.StringIO()
        ErrorLog(stream).constraint_error("T", "D", make_tx("01"))
        assert stream.getvalue().startswith("ERROR: ")

    def test_notice_is_not_an_error(self):
        stream = io.StringIO()
        ErrorLog(stream).notice("just so you know")
        assert stream.getvalue() == "NOTE: just so you know\n"


class TestFatalMessage:
    def test_has_type_description_and_file(self):
        # fatal_message() is a helper function that formats the message for FatalError
        assert fatal_message("Corrupt file", "bad line 3", "users.txt") == \
            "ERROR: Corrupt file: bad line 3 (file: users.txt)"


class TestFatalError:
    def test_is_an_exception_that_keeps_its_message(self):
        error = FatalError("ERROR: x")
        assert isinstance(error, Exception) and str(error) == "ERROR: x"