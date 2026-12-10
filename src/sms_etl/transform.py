from hashlib import sha1

def validate_rows(rows):
    '''Validates rows and stores them in a separate list. Adds a counter for invalid rows.
    Invalid rows are rows in the tsv with no tab, an invalid label (not 'spam' or 'ham', or an empty message.'''
    errors = {'missing_tab': 0, 'invalid_label': 0, 'empty_message': 0}
    valid_rows = []
    for row in rows:
        if row['label'] is None:
            errors['missing_tab'] += 1
        elif row['label'] not in ['ham', 'spam']:
            errors['invalid_label'] += 1
        elif row['message'].strip() == '':
            errors['empty_message'] += 1
        else:
            valid_rows.append(row)
    return valid_rows, errors

def deduplicate(valid_rows):
    '''Takes in the list of valid rows and returns a list of unique rows and a counter of duplicates. 
    Rows are dropped as duplicates if they are exact matches of label, message, spacing, and case.
    '''
    seen = set()
    unique_rows = []
    repeats = 0
    for row in valid_rows:
        key = (row['label'], row['message'])
        if key in seen:
            repeats += 1
        else:
            seen.add(key)
            unique_rows.append(row)
    return unique_rows, repeats

def add_features(unique_rows):
    '''Transforms unique rows by adding features and returns a new list of dictionaries with features.
    1. _id: first 12 hex chars of SHA-1 (cut for readability given size of actual dataset)
    2. char_count: all characters including spaces
    3. word_count: number of words (split on spaces)
    4. has_url: True if message contains http or www, else False
    5. has_digit: True if message contains a number, else False
    '''
    transformed_rows = []
    for row in unique_rows:
        unique_string = (row['label'] + '.' + row['message']).encode('utf-8') #turning into bytes for hashlib
        _id = sha1(unique_string).hexdigest()[:12] #unique identifier
        char_count = len(row['message'])
        word_count = len(row['message'].split())
        has_url = 'http' in row['message'].lower() or 'www' in row['message'].lower()
        has_digit = any(char.isdigit() for char in row['message'])
        transformed_rows.append({**row, '_id': _id, 'char_count': char_count, 'word_count': word_count, 'has_url': has_url, 'has_digit': has_digit})
    return transformed_rows


