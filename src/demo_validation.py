"""Viva demo: show how the pipeline rejects bad records.

The real TMDB extract is clean, so a normal run rejects 0 rows. This script takes
five real rows, breaks four of them on purpose, and sends them through the SAME
transform + Pydantic validation code the pipeline uses. Nothing in the real
outputs is touched: results go to data/processed/demo/.

    python -m src.demo_validation
"""
from pathlib import Path

import pandas as pd

from src.transform import PROJECT_ROOT, transform

RAW = PROJECT_ROOT / "data" / "raw" / "extracted_latest.csv"
DEMO_DIR = PROJECT_ROOT / "data" / "processed" / "demo"

# (column, bad value, which Title constraint it should break)
BREAKAGES = [
    ("vote_average", 11.5, "vote_average: Field(le=10), ratings are 0-10"),
    ("release_date", "2031-01-01", "release_date: not_in_future validator"),
    ("genres", "Cooking", "genres: genres_are_recognised validator"),
    ("id", -5, "id: Field(gt=0), ids must be positive"),
]


def main() -> None:
    sample = pd.read_csv(RAW).drop_duplicates(["id", "media_type"]).head(5).copy()
    sample["vote_count"] = sample["vote_count"].fillna(100).clip(lower=1)
    for row, (col, value, _) in enumerate(BREAKAGES):
        sample[col] = sample[col].astype(object)
        sample.iloc[row, sample.columns.get_loc(col)] = value

    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    demo_raw = DEMO_DIR / "demo_input.csv"
    sample.to_csv(demo_raw, index=False)

    summary = transform(raw_path=demo_raw, processed_dir=DEMO_DIR)
    print(f"Input rows: {summary['extracted']} | valid: {summary['valid']} "
          f"| rejected: {summary['rejected']}\n")

    rejected = pd.read_csv(DEMO_DIR / "rejected_records.csv")
    for _, r in rejected.iterrows():
        print(f"REJECTED  {r['media_type']} {r['id']}  '{r['title']}'")
        print(f"   reason: {r['error_reason']}\n")
    print(f"Full rejection log: {(DEMO_DIR / 'rejected_records.csv').relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
