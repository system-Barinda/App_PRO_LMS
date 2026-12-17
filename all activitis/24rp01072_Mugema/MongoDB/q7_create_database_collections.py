"""
Question 7: Database and Collection Creation
  a) Create the database college_management_nosql
  b) Create the four collections (with $jsonSchema validation rules)
  c) Unique indexes to prevent duplicate identifiers and registration numbers

Running this program again rebuilds the collections from scratch.
"""
from pymongo import ASCENDING
from pymongo.errors import CollectionInvalid, OperationFailure, PyMongoError

from db_config import COLLECTIONS, DATABASE_NAME, get_database

INT = ["int", "long"]
NUMBER = ["int", "long", "double", "decimal"]

VALIDATORS = {
    "departments": {
        "bsonType": "object",
        "required": ["department_id", "department_name", "location"],
        "properties": {
            "department_id": {"bsonType": INT, "minimum": 1},
            "department_name": {"bsonType": "string", "minLength": 2, "maxLength": 100},
            "location": {"bsonType": "string", "minLength": 1, "maxLength": 100},
        },
    },
    "students": {
        "bsonType": "object",
        "required": ["student_id", "registration_number", "full_name", "gender", "age", "department_id"],
        "properties": {
            "student_id": {"bsonType": INT, "minimum": 1},
            "registration_number": {"bsonType": "string", "pattern": "^[0-9]{2}RP[0-9]{5}$"},
            "full_name": {"bsonType": "string", "minLength": 3, "maxLength": 100},
            "gender": {"enum": ["Male", "Female"]},
            "age": {"bsonType": INT, "minimum": 15, "maximum": 60},
            "department_id": {"bsonType": INT, "minimum": 1},
        },
    },
    "results": {
        "bsonType": "object",
        "required": ["result_id", "student_id", "module_name", "marks"],
        "properties": {
            "result_id": {"bsonType": INT, "minimum": 1},
            "student_id": {"bsonType": INT, "minimum": 1},
            "module_name": {"bsonType": "string", "minLength": 2, "maxLength": 100},
            "marks": {"bsonType": NUMBER, "minimum": 0, "maximum": 100},
        },
    },
    "payments": {
        "bsonType": "object",
        "required": ["payment_id", "student_id", "amount_paid", "payment_date"],
        "properties": {
            "payment_id": {"bsonType": INT, "minimum": 1},
            "student_id": {"bsonType": INT, "minimum": 1},
            "amount_paid": {"bsonType": NUMBER, "exclusiveMinimum": True, "minimum": 0},
            "payment_date": {"bsonType": "date"},
        },
    },
}

# (collection, fields, unique?) -- Q7c
INDEXES = [
    ("departments", [("department_id", ASCENDING)], True),
    ("departments", [("department_name", ASCENDING)], True),
    ("students", [("student_id", ASCENDING)], True),
    ("students", [("registration_number", ASCENDING)], True),
    ("students", [("department_id", ASCENDING)], False),
    ("results", [("result_id", ASCENDING)], True),
    ("results", [("student_id", ASCENDING), ("module_name", ASCENDING)], True),  # one mark per module
    ("payments", [("payment_id", ASCENDING)], True),
    ("payments", [("student_id", ASCENDING)], False),
]


def main():
    client, db = get_database()  # Q7a: MongoDB creates the database on first write
    try:
        print(f"Using database: {DATABASE_NAME}")

        for name in COLLECTIONS:  # Q7b
            if name in db.list_collection_names():
                db.drop_collection(name)
                print(f"  Dropped old collection '{name}'")
            db.create_collection(name, validator={"$jsonSchema": VALIDATORS[name]},
                                 validationLevel="strict", validationAction="error")
            print(f"  Created collection '{name}' with schema validation")

        for coll, keys, unique in INDEXES:  # Q7c
            index_name = db[coll].create_index(keys, unique=unique)
            print(f"  Index {'(unique) ' if unique else ''}{coll}.{index_name}")

        print("\nCollections now in database:", ", ".join(sorted(db.list_collection_names())))
        print("Databases on server:", ", ".join(client.list_database_names()))
    except (CollectionInvalid, OperationFailure) as exc:
        print(f"[ERROR] Could not create collections/indexes: {exc}")
    except PyMongoError as exc:
        print(f"[ERROR] MongoDB error: {exc}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
