from airflow.decorators import dag, task
from airflow.models import Param
from pendulum import datetime
from pathlib import Path

from tasks.ingest import crawl
from tasks.validate import check_schema
from tasks.clean import clean
from tasks.features import compute_tfidf_features
from tasks.train import train_xgb


@dag(
    start_date=datetime(2025, 1, 1),
    schedule=None,  # Manual trigger only for testing
    catchup=False,
    default_args={"owner": "product-sentiment", "retries": 1},
    tags=["reviews", "sentiment"],
    params={
        "skip_scrape": Param(True, type="boolean", description="Skip scraping and use existing data"),
        "existing_data_path": Param("data/reviews.jsonl", type="string", description="Path to existing JSONL"),
    }
)
def reviews_pipeline():
    @task
    def ingest_task(**context):
        skip = context["params"]["skip_scrape"]
        existing = context["params"]["existing_data_path"]
        out = crawl(
            output_dir="data/raw",
            skip_scrape=skip,
            existing_data=existing if skip else None
        )
        return out

    @task
    def validate_task(raw_path: str):
        check_schema(raw_path, min_rows=5)
        return raw_path

    @task
    def clean_task(raw_path: str):
        cleaned = clean(raw_path, out_csv="data/clean_reviews.csv")
        return cleaned

    @task
    def features_task(clean_csv: str):
        feat_dir = compute_tfidf_features(clean_csv, out_dir="data/features/v1")
        return feat_dir

    @task
    def train_task(feat_dir: str):
        res = train_xgb(feat_dir, model_out="model/saved_models/xgb_sentiment.joblib")
        print(f"Model saved to: {res['model_path']}")
        print(f"Validation report:\n{res['report']}")
        return res

    raw = ingest_task()
    validated = validate_task(raw)
    cleaned = clean_task(validated)
    feats = features_task(cleaned)
    trained = train_task(feats)
    print(trained)


reviews_pipeline()
