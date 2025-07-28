import pytest
from airflow.models import DagBag
from pathlib import Path

def test_dag_loaded():
    """Test that the DAG loads without errors."""
    dagbag = DagBag(dag_folder="dags/", include_examples=False)
    assert "reviews_pipeline" in dagbag.dags
    assert len(dagbag.import_errors) == 0

def test_dag_structure():
    """Test DAG task dependencies."""
    dagbag = DagBag(dag_folder="dags/", include_examples=False)
    dag = dagbag.get_dag("reviews_pipeline")

    # Check all tasks exist
    expected_tasks = ["ingest_task", "validate_task", "clean_task", "features_task", "train_task"]
    actual_tasks = [task.task_id for task in dag.tasks]
    assert set(expected_tasks).issubset(set(actual_tasks))

    # Check dependencies
    ingest = dag.get_task("ingest_task")
    validate = dag.get_task("validate_task")
    assert validate in ingest.downstream_list

def test_dag_default_args():
    """Test DAG configuration."""
    dagbag = DagBag(dag_folder="dags/", include_examples=False)
    dag = dagbag.get_dag("reviews_pipeline")

    assert dag.default_args["owner"] == "product-sentiment"
    assert dag.default_args["retries"] == 1
    assert dag.catchup is False
