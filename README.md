# SMS-ETL

A containerized ETL pipeline that cleans the UCI SMS Spam Collection into analysis-ready JSON Lines, reports run metrics, and can optionally load the result into MongoDB Atlas.

[![CI](https://github.com/gaayathrimathuria/sms-etl/actions/workflows/ci.yml/badge.svg)](https://github.com/gaayathrimathuria/sms-etl/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.14-blue)
![Docker](https://img.shields.io/badge/docker-ready-2496ED)
![License](https://img.shields.io/badge/license-MIT-green)

Built as the final project for DS 2022: Intro to Computing at the University of Virginia School of Data Science (Fall 2026).

## Highlights

- **Reproducible:** One Docker image. No Python install is needed on the host.
- **Validated:** Bad rows are rejected with a recorded reason.
- **Deterministic:** Each message has a stable SHA-1 based `_id`, so reruns give identical output.
- **Idempotent database load:** Running `--mongo` twice creates no duplicates.
- **Observable:** Every run writes `run_metrics.json` (rows read, rejected (count and reasons), written, elapsed time).
- **Safe by default:** The container runs as a non-root user. Passed at run time and never included in the image, credentials remain private.

## Architecture

<img src="diagrams/architecture.png" alt="Architecture diagram" width="600">

| Stage | Module | Responsibility |
|---|---|---|
| Extract | `src/sms_etl/extract.py` | Read the TSV. Splits each line on the first tab into a dictionary of {`label`: (either 'spam' or 'ham') and `message`: (full text read as utf-8)}. |
| Transform | `src/sms_etl/transform.py` | Validates rows for missing tabs, empty messages, and invalid 'spam' and 'ham' labels. Removes exact duplicates, and adds the features of character count, word count, whether or not a url is present, and whether or not the message contains digits. |
| Load | `src/sms_etl/load.py` | Write `messages.jsonl`. With flag `--mongo`, upserts into MongoDB Atlas. |
| Orchestrate | `src/sms_etl/pipeline.py` | Run the stages in order, count rows, write `run_metrics.json`. |

## Quick start

You only need Docker (Rancher Desktop with the `dockerd (moby)` engine, or Docker Desktop). The first build downloads dependencies, so it may take a minute.

```bash
git clone https://github.com/gaayathrimathuria/sms-etl.git
cd sms-etl

# Setup:
docker build -t sms-etl:0.1.0 .
mkdir -p output

# Pipeline (sample data):
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD/output:/sms_etl/output" sms-etl:0.1.0

# Run the automated tests inside the container
docker run --rm --entrypoint python sms-etl:0.1.0 -m pytest -p no:cacheprovider
```

### Run locally without Docker

Needs [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run python -m sms_etl.pipeline data/sms_sample.tsv
uv run pytest
```

### Optional: Load into MongoDB Atlas

This needs your own Atlas cluster that accepts connections from your IP address. The default run and the tests need no account.

```bash
export MONGODB_ATLAS_URL='...'
export MONGODB_ATLAS_USER='...'
read -s MONGODB_ATLAS_PWD && export MONGODB_ATLAS_PWD   # type the password; it is not echoed

mkdir -p output
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD/output:/sms_etl/output" \
  -e MONGODB_ATLAS_URL -e MONGODB_ATLAS_USER -e MONGODB_ATLAS_PWD \
  sms-etl:0.1.0 data/sms_sample.tsv --mongo
```

The variables are passed by name, so the password does not appear in the command. Documents go into database `SMS`, collection `messages`, keyed by `_id`. Each run adds a `mongo_results` entry (documents created and modified) to `run_metrics.json`.

Loading the full dataset created 5,131 new documents (40 already existed from the sample run) and modified 0; rerunning created 0 and modified 0.

## Results

On the included 44-row sample. The same pipeline can also be run on the full spam and ham dataset:

| Metric | Value |
|---|---|
| Rows read | 44 |
| Rows rejected | 4 (1 missing tab, 1 invalid label, 1 empty message, 1 duplicate) |
| Rows written | 40 |

```json
{
  "rows_read": 44,
  "rows_rejected": 4,
  "rejected_reasons": {
    "missing_tab": 1,
    "invalid_label": 1,
    "empty_message": 1,
    "duplicates": 1
  },
  "rows_transformed": 40,
  "rows_written": 40,
  "start_time": "2026-12-10T22:28:22.312648+00:00",
  "time_elapsed": 0.0033
}
```

On the full spam and ham dataset, as well as with MongoDB Atlas upsert:

```
{
  "rows_read": 5574,
  "rows_rejected": 403,
  "rejected_reasons": {
    "missing_tab": 0,
    "invalid_label": 0,
    "empty_message": 0,
    "duplicates": 403
  },
  "rows_transformed": 5171,
  "rows_written": 5171,
  "mongo_results": {
    "created": 5131,
    "modified": 0
  },
  "start_time": "2026-12-18T21:29:39.801908+00:00",
  "time_elapsed": 10.1536
}
```

`output/messages.jsonl` holds one JSON object per line, for example:

```json
{"label": "ham", "message": "Go until jurong point, crazy.. Available only in bugis n great world la e buffet... Cine there got amore wat...", "_id": "18180b1636dd", "char_count": 111, "word_count": 20, "has_url": false, "has_digit": false}
```

## Configuration

Command-line options (`python -m sms_etl.pipeline --help`):

| Option | Default | Meaning |
|---|---|---|
| `filename` (positional) | required | Input TSV file. The Docker image runs `data/sms_sample.tsv` when no arguments are given. |
| `--out` | `output` | Folder for the output files |
| `--mongo` | off | Also upsert the rows into MongoDB Atlas |

Environment variables, needed only with `--mongo` (see `.env.example`):
`MONGODB_ATLAS_URL`, `MONGODB_ATLAS_USER`, `MONGODB_ATLAS_PWD`. Never commit real values.

## Design decisions and reasoning

- **Extract reads everything, then transform validates.** Extract never discards anything. A line without a tab gets `label: None`, and the Transform stage decides what to do with it. Each stage remains easy to test and the criteria remain easy to change, which helped meet spec for the class assignment.
- **Rejection reasons are counted.** Each bad row is counted once under the first rule it fails: `missing_tab`, `invalid_label`, `empty_message`. A message with only spaces counts as empty because useful metrics can't really be computed for it.
- **Duplicates are exact.** Two rows are duplicates only if the label and message match exactly, including case and spaces. The first copy is kept.
- **Stable IDs.** `_id` is the first 12 hex characters of the SHA-1 of `label.message`. I chose to truncate the characters for readability given the size of the full dataset.
- **Upserts, not inserts.** MongoDB writes use `UpdateOne(..., upsert=True)` in one `bulk_write`, so a second run creates 0 and modifies 0 documents.
- **Container hygiene.** Dependencies are installed from `uv.lock` before the code is copied (better build caching); the process runs as the non-root user `app`.

Fields added to each message: `_id`, `char_count`, `word_count`, `has_url` (contains `http` or `www`), `has_digit`.

## Tests

`tests/test_etl.py` has 7 tests: extraction, validation (invalid data), deduplication, features, `write_jsonl`, missing credentials, and the complete pipeline on `data/sms_sample.tsv` compared with `tests/expected/sample_messages.jsonl`. Run them with `uv run pytest`, or inside the container as shown in "Quick start."

## Limitations and next steps

**Limitations**

- The whole file is read into memory, which is fine for 5.5k rows but wouldn't scale.
- Validation was handwritten for classroom purposes. A schema library would be a better replacement.
  
**Next steps**

- This data cleaning could be useful to feed a spam classifier in the future.
  
## Data source and credits

- **Dataset:** SMS Spam Collection, UCI Machine Learning Repository: <https://archive.ics.uci.edu/dataset/228/sms+spam+collection>
- **Authors:** Tiago A. Almeida, José María Gómez Hidalgo, Akebo Yamakami.
- **License:** CC BY 4.0 (stated on the UCI page).
- **Paper:** Almeida, T.A., Gómez Hidalgo, J.M., Yamakami, A. *Contributions to the study of SMS Spam Filtering: New Collection and Results.* Proceedings of the 2011 ACM Symposium on Document Engineering (DocEng '11), Mountain View, CA, 2011.
- **Sample in this repo:** `data/sms_sample.tsv` holds the first 40 messages plus four rows added by hand to exercise the checks (one empty message, one invalid label, one line without a tab, one exact duplicate). The full dataset is not included.

## License

Code: MIT, see `LICENSE`. The dataset keeps its own license (CC BY 4.0), see above.
