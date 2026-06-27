"""Pytest bootstrap: ensure the backend dir is importable as the package root."""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
