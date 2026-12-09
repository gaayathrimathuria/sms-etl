import pytest
from sms_etl.extract import extract
from sms_etl.transform import validate_rows, deduplicate

def test_extraction():
    ''' Test the extraction of the data from the small.tsv file '''
    extraction = extract("tests/fixtures/small.tsv")
    assert extraction == [
    {'label': 'ham',  'message': 'Hello there'},
    {'label': 'spam', 'message': 'WIN £5 now'},
    {'label': 'ham',  'message': 'See you at 5'},
    {'label': 'ham',  'message': 'Hello there'},
    {'label': 'ham',  'message': 'hello there '},
    {'label': 'spam', 'message': 'free\tentry'},
    {'label': 'junk', 'message': 'Not a label'},
    {'label': 'ham',  'message': ''},
    {'label': None,   'message': 'On my way'},
]

def test_validation():
    ''' Test the validation of the data from the small.tsv file '''
    valid_rows, errors = validate_rows(extract("tests/fixtures/small.tsv"))
    print(errors)
    assert len(valid_rows) == 6
    assert errors == {'missing_tab': 1, 'invalid_label': 1, 'empty_message': 1}

def test_deduplication():
    '''Test whether exact duplicates are removed from the small.tsv file'''
    valid_rows, errors = validate_rows(extract("tests/fixtures/small.tsv"))
    unique_rows, repeats = deduplicate(valid_rows)
    assert len(unique_rows) == 5
    assert repeats == 1