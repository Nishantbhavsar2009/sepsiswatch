"""Parse raw .psv files into cached pickles (data/processed/). Usage: python scripts/prepare_data.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sepsiswatch.data import load_set  # noqa: E402

(ROOT / "data/processed").mkdir(parents=True, exist_ok=True)
EXPECTED = {"A": 20336, "B": 20000}
for h in ("A", "B"):
    n = len(list((ROOT / "data/raw" / f"set{h}").glob("p*.psv")))
    assert n == EXPECTED[h], f"set{h}: found {n} files, expected {EXPECTED[h]}; rerun scripts/download_data.sh"
    df = load_set(ROOT / "data/raw" / f"set{h}", h)
    df.to_pickle(ROOT / "data/processed" / f"set{h}.pkl")
    print(h, df.shape, df.pid.nunique(), "patients")
