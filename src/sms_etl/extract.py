def extract(path):
    with open(path, encoding='utf-8') as file: #utf encoding for non-ascii characters
        rows = []
        for line in file:
            text = line.rstrip('\n')
            line_list = text.split('\t', 1) #cutting at the first tab
            if len(line_list) == 2:
                label, message = line_list
                rows.append({'label': label, 'message': message})
            else:
                rows.append({'label': None, 'message': text})
    return rows