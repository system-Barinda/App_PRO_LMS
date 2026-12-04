"""
Question 8: Document Insertion and Retrieval
  a) 5 department documents       b) 20 student documents
  c) 3 result documents / student d) 20+ payment documents
  e) Retrieve and display all documents in the four collections

Run q7_create_database_collections.py first. Existing documents are
cleared first so the program can be run several times.
"""
from datetime import datetime

from pymongo.errors import BulkWriteError, PyMongoError

from db_config import get_database
from helpers import print_table
from sample_data import DEPARTMENTS, PAYMENTS, RESULTS, STUDENTS

DOCUMENTS = {
    "departments": [
        {"department_id": d, "department_name": n, "location": loc} for d, n, loc in DEPARTMENTS
    ],
    "students": [
        {"student_id": s, "registration_number": r, "full_name": n, "gender": g, "age": a, "department_id": d}
        for s, r, n, g, a, d in STUDENTS
    ],
    "results": [
        {"result_id": r, "student_id": s, "module_name": m, "marks": mk} for r, s, m, mk in RESULTS
    ],
    "payments": [
        {"payment_id": p, "student_id": s, "amount_paid": amt, "payment_date": datetime.strptime(dt, "%Y-%m-%d")}
        for p, s, amt, dt in PAYMENTS
    ],
}

COLUMNS = {
    "departments": ["department_id", "department_name", "location"],
    "students": ["student_id", "registration_number", "full_name", "gender", "age", "department_id"],
    "results": ["result_id", "student_id", "module_name", "marks"],
    "payments": ["payment_id", "student_id", "amount_paid", "payment_date"],
}

ID_FIELD = {"departments": "department_id", "students": "student_id",
            "results": "result_id", "payments": "payment_id"}


def insert_all(db):
    for name, docs in DOCUMENTS.items():  # Q8 a-d
        db[name].delete_many({})
        result = db[name].insert_many(docs, ordered=True)
        print(f"Inserted {len(result.inserted_ids)} documents into '{name}'")


def display_all(db):  # Q8e
    for name, columns in COLUMNS.items():
        docs = list(db[name].find({}, {"_id": 0}).sort(ID_FIELD[name], 1))
        print_table(docs, columns, title=f"All documents in '{name}'")


def main():
    client, db = get_database()
    try:
        insert_all(db)
        display_all(db)
    except BulkWriteError as exc:
        print("[ERROR] Insert rejected (duplicate key or validation rule):")
        for err in exc.details.get("writeErrors", [])[:5]:
            print("   -", err.get("errmsg"))
    except PyMongoError as exc:
        print(f"[ERROR] MongoDB error: {exc}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
