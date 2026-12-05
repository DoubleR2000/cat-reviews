"""Tests run on synthetic prices only. This flag makes every data loader refuse,
so a test that reaches for real data fails loudly instead of reading it."""
import os
import sys
from pathlib import Path

os.environ["RESEARCH_TESTS"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "replications" / "century_industry_trends"))
