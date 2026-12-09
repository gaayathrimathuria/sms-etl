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