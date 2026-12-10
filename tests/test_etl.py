import pytest
import json
from sms_etl.extract import extract
from sms_etl.transform import validate_rows, deduplicate, add_features
from sms_etl.load import write_jsonl, get_atlas_settings
from sms_etl.pipeline import analyze_messages

def read_jsonl(path):
    '''Helper function to read a jsonl file and return a list of dictionaries. Used for complete pipeline test.'''
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]

def test_extraction():
    ''' Test the extraction of the data from the small.tsv file: 
    1. dict of label and message
    2. 'none' if a row is missing tab
    3. preservation of tabs within a text message
    '''
    extraction = extract("tests/fixtures/small.tsv")
    assert extraction == [
    {'label': 'ham', 'message': 'Hello there'},
    {'label': 'spam', 'message': 'WIN £5 now'},
    {'label': 'ham', 'message': 'See you at 5'},
    {'label': 'ham', 'message': 'Hello there'},
    {'label': 'ham', 'message': 'hello there '},
    {'label': 'spam', 'message': 'free\tentry'},
    {'label': 'junk', 'message': 'Not a label'},
    {'label': 'ham', 'message': ''},
    {'label': None, 'message': 'On my way'}]

def test_validation():
    ''' Test the validation of the data from the small.tsv file:
     1. rows with a missing tab are left out of valid_rows
     2. rows with an invalid label are left out of valid_rows
     3. rows with an empty message are left out of valid_rows
     4. each case is counted
    '''
    valid_rows, errors = validate_rows(extract("tests/fixtures/small.tsv"))
    assert len(valid_rows) == 6
    assert errors == {'missing_tab': 1, 'invalid_label': 1, 'empty_message': 1}

def test_deduplication():
    '''Test whether exact duplicates are removed from the small.tsv file. 
    An exact duplicate contains the same label, spacing, and case.
    '''
    valid_rows, errors = validate_rows(extract("tests/fixtures/small.tsv"))
    unique_rows, repeats = deduplicate(valid_rows)
    assert len(unique_rows) == 5
    assert repeats == 1

def test_features():
    '''Test whether features are added in the correct format. 
    Exact criteria described in add_features() in sms_etl.transform'''
    rows = [{'label': 'spam', 'message': 'call 5 www.x.com'},
            {'label': 'ham',  'message': 'hi there'}]
    transformed_rows = add_features(rows)
    expected = [{'label': 'spam', 'message': 'call 5 www.x.com', '_id': '4dbdbb5f28d4', 'char_count': 16, 
                 'word_count': 3, 'has_url': True,  'has_digit': True},
                {'label': 'ham',  'message': 'hi there', '_id': '3bd97ad8e900', 'char_count': 8,
                 'word_count': 2, 'has_url': False, 'has_digit': False}]
    assert transformed_rows == expected
                
def test_write_jsonl(tmp_path):
    '''Tests write jsonl.
    1. checks number of lines and utf-8 encoding
    2. tests that the folder is created if it does not exist yet
    3. empty input writes an empty file
    '''
    rows = [{"_id": "a1", "label": "spam", "message": "WIN £5 now"},
            {"_id": "b2", "label": "ham", "message": "hi there"}]
    path = tmp_path / "sub" / "out.jsonl"      # the folder "sub" does not exist yet
    count = write_jsonl(rows, path)
    text = path.read_text(encoding="utf-8")
    assert [json.loads(line) for line in text.splitlines()] == rows
    assert "£" in text
    assert write_jsonl([], path) == 0
    assert path.read_text(encoding="utf-8") == ""
    

def test_get_atlas_settings_without_credentials_raises(monkeypatch):
    '''Uses monkeypatch to temporarily remove one environment variable and check that ValueError is raised.'''
    monkeypatch.delenv("MONGODB_ATLAS_URL", raising=False)
    with pytest.raises(ValueError):
        get_atlas_settings()

def test_pipeline_on_sample_data(tmp_path):
    '''Test of whole pipeline on the supplied sample data (data/sms_sample.tsv).'''
    metrics = analyze_messages("data/sms_sample.tsv", tmp_path)
    assert metrics["rows_read"] == 44
    assert metrics["rows_rejected"] == 4
    assert metrics["rejected_reasons"] == {"missing_tab": 1, "invalid_label": 1, "empty_message": 1, "duplicates": 1}
    assert metrics["rows_written"] == 40
    assert metrics["rows_read"] == metrics["rows_rejected"] + metrics["rows_written"]
    assert read_jsonl(tmp_path / "messages.jsonl") == read_jsonl("tests/expected/sample_messages.jsonl")