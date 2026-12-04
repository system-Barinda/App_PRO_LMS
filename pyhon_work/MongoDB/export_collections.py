"""
Export the four collections to JSON files (submission instruction 9).

Files are written to MongoDB/exports/<collection>.json as a JSON array in
MongoDB Extended JSON, so they can be re-imported with:
    mongoimport --db college_management_nosql --collection students --jsonArray --file students.json
or through MongoDB Compass (Add Data -> Import JSON).
"""
from pathlib import Path

from bson import json_util
from pymongo.errors import PyMongoError

from db_config import COLLECTIONS, get_database

EXPORT_DIR = Path(__file__).resolve().parent / "exports"


def main():
    client, db = get_database()
    try:
        EXPORT_DIR.mkdir(exist_ok=True)
        for name in COLLECTIONS:
            docs = list(db[name].find())
            path = EXPORT_DIR / f"{name}.json"
            path.write_text(json_util.dumps(docs, indent=2), encoding="utf-8")
            print(f"Exported {len(docs):>3} documents -> {path}")
    except (PyMongoError, OSError) as exc:
        print(f"[ERROR] Export failed: {exc}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
