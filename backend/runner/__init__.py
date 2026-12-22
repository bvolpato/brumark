"""Benchmark runner module."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.runner import BenchmarkRunner

__all__ = ["BenchmarkRunner"]

