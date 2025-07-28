import pytest
from pathlib import Path
from tasks.ingest import crawl

@pytest.fixture
def sample_data(tmp_path):
    """Create sample JSONL for testing."""
    data_file = tmp_path / "sample.jsonl"
    data_file.write_text('{"product_url": "test.com", "review": "good", "star": 5}\n')
    return str(data_file)

def test_crawl_skip_scrape(tmp_path, sample_data):
    """Test crawl with skip_scrape=True."""
    output = crawl(
        output_dir=str(tmp_path / "raw"),
        skip_scrape=True,
        existing_data=sample_data
    )

    assert Path(output).exists()
    content = Path(output).read_text()
    assert "good" in content
