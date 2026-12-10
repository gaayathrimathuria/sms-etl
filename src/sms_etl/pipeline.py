from sms_etl import extract, transform, load
import logging
import os
import json
import time
from datetime import datetime, timezone
import argparse

logger = logging.getLogger(__name__)

def analyze_messages(filename, dest_dir, mongo=False):
    ''' Takes in the filename of the SMS tsv and the destination directory (from the command line).
    Extracts, transforms, and loads the data into a jsonl file in the destination directory.
    If the --mongo flag is set, it will also load the data into MongoDB Atlas. 
    Returns a dictionary of metrics to facilitate testing.
    '''
    logger.info("Starting ETL pipeline")
    start = time.perf_counter()
    start_str = datetime.now(timezone.utc).isoformat()
    metrics = {}
    metrics_file = os.path.join(dest_dir, "run_metrics.json")
    #extract
    rows = extract.extract(filename)
    logger.info("Extracted %s rows", len(rows))
    metrics['rows_read'] = len(rows)

    #transform
    valid_rows, errors = transform.validate_rows(rows)
    unique_rows, repeats = transform.deduplicate(valid_rows)
    transformed_rows = transform.add_features(unique_rows)
    logger.info("Transformed %s rows with %s duplicates removed. %s invalid rows.", len(transformed_rows), repeats, sum(errors.values()))
    metrics['rows_rejected'] = sum(errors.values()) + repeats
    metrics['rejected_reasons'] = {**errors, 'duplicates': repeats}
    metrics['rows_transformed'] = len(transformed_rows)

    #load
    output_file = os.path.join(dest_dir, "messages.jsonl")
    metrics['rows_written'] = load.write_jsonl(transformed_rows, output_file)
    if mongo:
        metrics['mongo_results'] = load.save_to_atlas(transformed_rows)
        logger.info("Created %s rows in MongoDB Atlas. Modified %s rows.", metrics['mongo_results']['created'], metrics['mongo_results']['modified'])
    metrics['start_time'] = start_str
    metrics['time_elapsed'] = round(time.perf_counter() - start, 4)
    logger.info("ETL pipeline completed in %.4f seconds. Writing metrics to %s", metrics['time_elapsed'], metrics_file)
    with open(metrics_file, 'w', encoding='utf-8') as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    return metrics

def main():
    '''Parser for command line arguments. Calls analyze_messages() with the arguments.'''
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    parser = argparse.ArgumentParser(description='Extract, tranform, and load pipeline for "ham" and "spam" SMS messages')
    parser.add_argument("filename", help="file to read")
    parser.add_argument("--out", default='output', help="directory to write output files")
    parser.add_argument("--mongo", default=False, action='store_true', help="save to MongoDB Atlas")
    args = parser.parse_args()
    analyze_messages(args.filename, args.out, args.mongo)

if __name__ == "__main__":
    main()

