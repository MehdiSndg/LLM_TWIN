# src/llm_twin/steps/persist_mongo.py
from typing import List, Dict, Any
from datetime import datetime
from pymongo import MongoClient, errors as mongo_errors
from zenml import step

MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "celal_sengor_db"
COLL_NAME = "custom_sources"

def ensure_index(coll):
    try:
        coll.create_index({"url": 1}, unique=True)
    except Exception:
        pass

@step(enable_cache=False)
def persist_to_mongo(docs: List[Dict[str, Any]]) -> Dict[str, int]:
    client = MongoClient(MONGO_URI)
    coll = client[DB_NAME][COLL_NAME]
    ensure_index(coll)

    ins, upd, fail = 0, 0, 0
    for d in docs:
        try:
            res = coll.update_one(
                {"url": d["url"]},
                {
                    "$set": {
                        "url": d["url"],
                        "type": d.get("type"),
                        "source": d.get("source"),
                        "content": d.get("content"),
                        "meta": d.get("meta"),
                        "fetched_at": d.get("fetched_at"),
                    },
                    "$setOnInsert": {"created_at": datetime.utcnow()},
                },
                upsert=True,
            )
            if res.upserted_id is not None:
                ins += 1
            else:
                upd += 1
        except mongo_errors.PyMongoError:
            fail += 1

    return {"inserted": ins, "updated": upd, "failed": fail}
