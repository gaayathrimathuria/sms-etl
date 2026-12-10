import json
import os
import logging

from pymongo import MongoClient, UpdateOne
from pymongo.errors import PyMongoError

logger = logging.getLogger(__name__)

database = "SMS"
collection = "messages"

def write_jsonl(rows, filename):
    """Write a list of dictionaries to a JSONL file. Returns the number of rows written."""
    folder = os.path.dirname(filename)
    if folder: #only when there is a folder part
        os.makedirs(folder, exist_ok=True)
    written = 0 #adding a counter for results
    with open(filename, 'w', encoding='utf-8') as f:
        for row in rows:
            json.dump(row, f, ensure_ascii=False)
            f.write('\n')
            written += 1
    return written

def get_atlas_settings():
    """Return url, user, and password for MongoDB Atlas. Read from environment variables.
    Raises ValueError if the environment variables are not set.
    """
    # The environment variables, when they are set
    if "MONGODB_ATLAS_URL" in os.environ and "MONGODB_ATLAS_USER" in os.environ and "MONGODB_ATLAS_PWD" in os.environ:
        return {
            "url": os.environ["MONGODB_ATLAS_URL"],
            "user": os.environ["MONGODB_ATLAS_USER"],
            "password": os.environ["MONGODB_ATLAS_PWD"],
        }
    else:
        raise ValueError('Set MONGODB_ATLAS_URL, MONGODB_ATLAS_USER and MONGODB_ATLAS_PWD environment variables.')

def connect():
    """Returns a new client for MongoDB Atlas using the atlas settings. 
    Has to be closed with client.close() when done.
    """
    settings = get_atlas_settings()
    return MongoClient(
        settings["url"],
        username=settings["user"],
        password=settings["password"],
        serverSelectionTimeoutMS=10000,  # fail after 10 s instead of 30 s
    )

def save_to_atlas(transformed_rows):
    """Connects to Atlas and loads the transformed rows passed in as an argument. Always closes the connection.
    Returns the metrics from the load_mongo function, which is a dictionary with number of created and modified rows.
    """
    client = connect()
    try:
        texts = client[database][collection]
        result = load_mongo(texts, transformed_rows)
    except PyMongoError as e:
        logger.error("Error loading data into MongoDB: %s", e)
        raise
    finally:
        client.close()  # closes the connections to Atlas, also after an error
    return result
      

def load_mongo(texts, transformed_rows):
    """Takes in collection name and transformed rows to create or update messages in MongoDB Atlas. 
    Each message is uniquely identified by its _id field. Returns a dictionary with number of created and modified rows."""
    if transformed_rows:
        operations = [UpdateOne({"_id": row["_id"]}, {"$set": row}, upsert=True) for row in transformed_rows]
        result = texts.bulk_write(operations)
        metrics ={'created': result.upserted_count, 'modified': result.modified_count}
        return metrics
    else:
        logger.info("No valid data to load into MongoDB.")
        metrics = {'created': 0, 'modified': 0}
        return metrics