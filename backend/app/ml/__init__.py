"""Adapter exposing the standalone top-level ``ml`` package to the backend.

The ML engine lives in ``<repo>/ml`` so it can be developed, tested and evaluated
independently of the web app. This module puts the repo root on ``sys.path``.
"""
import sys
from pathlib import Path

_root = Path(__file__).resolve().parents[3]
if (_root / "ml").is_dir() and str(_root) not in sys.path:
    sys.path.insert(0, str(_root))
