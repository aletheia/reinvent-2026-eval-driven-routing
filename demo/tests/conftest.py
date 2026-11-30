"""Pytest bootstrap: put demo/ on sys.path so tests import the modules by name."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
