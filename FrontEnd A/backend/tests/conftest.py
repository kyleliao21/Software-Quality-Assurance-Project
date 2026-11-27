"""conftest.py
pytest runs this file automatically before any test.
It puts the backend/ folder on Python's import path, so a test can write
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))