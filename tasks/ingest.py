import subprocess
import json
import shutil
from pathlib import Path
from datetime import date

STATE_FILE = "data/.scrape_state.json"

def load_state():
    """Load set of already-scraped product URLs."""
    if Path(STATE_FILE).exists():
        with open(STATE_FILE, "r") as f:
            return set(json.load(f).get("scraped_products", []))
    return set()

def save_state(product_urls: set):
    """Persist scraped product URLs."""
    Path(STATE_FILE).parent.mkdir(parents=True, exist_ok=True)
    with open(STATE_FILE, "w") as f:
        json.dump({"scraped_products": list(product_urls)}, f)

def crawl(output_dir: str | Path = "data/raw", only_new: bool = True, skip_scrape: bool = False, existing_data: str = None):
    """
    Run spider or copy existing data.

    Args:
        output_dir: Where to save scraped data
        skip_scrape: If True, copy existing_data instead of scraping
        existing_data: Path to existing JSONL file (e.g., "data/reviews.jsonl")

    Returns:
        Path to JSONL snapshot
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    out_path = output_dir / f"reviews-{date.today().isoformat()}.jsonl"

    if skip_scrape and existing_data:
        # Copy existing data instead of scraping
        shutil.copy(existing_data, out_path)
        return str(out_path)

    if only_new:
        scraped = load_state()
        # Pass scraped URLs to spider via environment or custom arg
        # (requires modifying scrape.py to accept a filter list)
        cmd = ["scrapy", "runspider", "scrape.py",
               "-a", f"skip_urls={','.join(scraped)}",
               "-o", str(out_path)]
    else:
        cmd = ["scrapy", "runspider", "scrape.py", "-o", str(out_path)]

    subprocess.check_call(cmd)

    # Track newly scraped products
    if out_path.exists():
        new_products = set()
        with open(out_path, "r") as f:
            for line in f:
                obj = json.loads(line)
                new_products.add(obj["product_url"])
        save_state(new_products.union(load_state()))

    return str(out_path)
