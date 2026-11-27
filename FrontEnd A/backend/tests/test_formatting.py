"""Unit tests for formatting.py: pad_right, parse_cents, format_cents (statement coverage)."""
import pytest

from formatting import format_cents, pad_right, parse_cents


class TestPadRight:
    # pad_right has one statement, so one test already covers it; the extra tests
    # check the three situations (shorter / exact / longer) so a wrong rule is caught
    def test_short_text_is_padded_with_spaces(self):
        assert pad_right("abc", 6) == "abc   "

    def test_text_of_exact_width_is_unchanged(self):
        assert pad_right("abcdef", 6) == "abcdef"

    def test_long_text_is_cut_to_width(self):
        assert pad_right("abcdef", 3) == "abc"

    def test_empty_text_becomes_all_spaces(self):
        assert pad_right("", 4) == "    "


class TestParseCents:
    # parse_cents has one statement, so one test already covers it; the extra tests
    @pytest.mark.parametrize("text, expected", [
        ("000500.00", 50000),     
        ("15.5", 1550),           
        ("15", 1500),             
        ("15.", 1500),            
        ("0.05", 5),      
        ("  15.00  ", 1500),
    ])
    def test_valid_amount(self, text, expected):
        assert parse_cents(text) == expected

    # Each of these hits a different part of the "is it invalid?" condition
    @pytest.mark.parametrize("text", [
        "",          
        "   ",       
        "abc",       
        "-5",       
        ".50",       
        "1.234",     
        "1.2x",      
        "1.2.3",    
    ])
    def test_invalid_amount_raises_value_error(self, text):
        # pytest.raises passes only if the code raises that exception inside the block
        with pytest.raises(ValueError):
            parse_cents(text)


class TestFormatCents:
    @pytest.mark.parametrize("cents, width, expected", [
        (50000, 9, "000500.00"),   
        (0, 6, "000.00"),          
        (99999, 6, "999.99"),      
        (5, 6, "000.05"),          
        (1550, 9, "000015.50"),
    ])
    def test_money_text(self, cents, width, expected):
        assert format_cents(cents, width) == expected

    def test_round_trip_with_parse_cents(self):
        # format then parse must give back the original number
        assert parse_cents(format_cents(123456, 9)) == 123456