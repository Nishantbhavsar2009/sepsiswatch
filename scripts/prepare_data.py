"""Parse raw .psv files into cached pickles (data/processed/). Usage: python scripts/prepare_data.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sepsiswatch.data import load_set  # noqa: E402

for h in ("A", "B"):
    df = load_set(ROOT / "data/raw" / f"set{h}", h)
    df.to_pickle(ROOT / "data/processed" / f"set{h}.pkl")
    print(h, df.shape, df.pid.nunique(), "patients")
