import json
from pathlib import Path

REQUIRED_KEYS = {"product_url", "review", "star"}

def check_schema(jsonl_path: str, min_rows: int = 10):
    """
    Very small schema/row-count check for the raw JSONL snapshot.
    Raises ValueError on failure.
    """
    path = Path(jsonl_path)
    if not path.exists():
        raise FileNotFoundError(jsonl_path)

    count = 0
    with path.open("r", encoding="utf8") as fh:
        for line in fh:
            count += 1
            obj = json.loads(line)
            if not REQUIRED_KEYS.issubset(obj.keys()):
                raise ValueError(f"Missing keys in row {count}: {set(obj.keys())}")
    if count < min_rows:
        raise ValueError(f"Not enough rows: {count} < {min_rows}")
    return True
