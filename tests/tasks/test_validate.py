import pytest
from pathlib import Path
from tasks.validate import check_schema

@pytest.fixture
def valid_jsonl(tmp_path):
    """Create valid JSONL fixture."""
    file = tmp_path / "valid.jsonl"
    for i in range(15):
        file.write_text(
            f'{{"product_url": "test.com/{i}", "review": "good {i}", "star": 5}}\n',
            mode="a"
        )
    return str(file)

def test_check_schema_valid(valid_jsonl):
    """Test schema validation passes for valid data."""
    assert check_schema(valid_jsonl, min_rows=10) is True

def test_check_schema_missing_file():
    """Test schema validation fails for missing file."""
    with pytest.raises(FileNotFoundError):
        check_schema("nonexistent.jsonl")

def test_check_schema_too_few_rows(tmp_path):
    """Test schema validation fails with insufficient rows."""
    file = tmp_path / "small.jsonl"
    file.write_text('{"product_url": "test.com", "review": "ok", "star": 4}\n')

    with pytest.raises(ValueError, match="Not enough rows"):
        check_schema(str(file), min_rows=10)
