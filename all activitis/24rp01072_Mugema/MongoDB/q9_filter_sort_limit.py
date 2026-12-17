"""
Question 9: Document Filtering, Sorting and Limiting
  a) Students aged between 20 and 25
  b) Students with at least 70 marks in a specified module
  c) Results in descending order of marks
  d) Five best-performing students by average marks
  e) Students whose total payments are below 150,000 RWF (including non-payers)
"""
from pymongo.errors import PyMongoError

from db_config import get_database
from helpers import ask_text, print_table

PAYMENT_LIMIT = 150000


def students_aged_20_to_25(db):  # Q9a
    docs = db.students.find({"age": {"$gte": 20, "$lte": 25}}, {"_id": 0}).sort("age", 1)
    print_table(list(docs), ["registration_number", "full_name", "gender", "age", "department_id"],
                "Q9a - Students aged between 20 and 25")


def students_with_70_in_module(db, module):  # Q9b
    pipeline = [
        {"$match": {"module_name": module, "marks": {"$gte": 70}}},
        {"$lookup": {"from": "students", "localField": "student_id",
                     "foreignField": "student_id", "as": "student"}},
        {"$unwind": "$student"},
        {"$project": {"_id": 0, "registration_number": "$student.registration_number",
                      "full_name": "$student.full_name", "module_name": 1, "marks": 1}},
        {"$sort": {"marks": -1}},
    ]
    print_table(list(db.results.aggregate(pipeline)),
                ["registration_number", "full_name", "module_name", "marks"],
                f"Q9b - Students with at least 70 marks in '{module}'")


def results_by_marks_desc(db):  # Q9c
    docs = db.results.find({}, {"_id": 0}).sort([("marks", -1), ("student_id", 1)])
    print_table(list(docs), ["result_id", "student_id", "module_name", "marks"],
                "Q9c - Examination results (highest marks first)")


def top_five_students(db):  # Q9d
    pipeline = [
        {"$group": {"_id": "$student_id", "average_marks": {"$avg": "$marks"}, "modules": {"$sum": 1}}},
        {"$sort": {"average_marks": -1}},
        {"$limit": 5},
        {"$lookup": {"from": "students", "localField": "_id", "foreignField": "student_id", "as": "student"}},
        {"$unwind": "$student"},
        {"$project": {"_id": 0, "registration_number": "$student.registration_number",
                      "full_name": "$student.full_name", "modules": 1,
                      "average_marks": 1}},
    ]
    rows = list(db.results.aggregate(pipeline))
    for rank, row in enumerate(rows, start=1):
        row["rank"] = rank
        row["average_marks"] = round(row["average_marks"], 2)
    print_table(rows, ["rank", "registration_number", "full_name", "modules", "average_marks"],
                "Q9d - Five best-performing students")


def low_payers(db):  # Q9e
    pipeline = [
        {"$lookup": {"from": "payments", "localField": "student_id",
                     "foreignField": "student_id", "as": "payments"}},
        # $sum of an empty array is 0, so students with no payments are kept
        {"$addFields": {"total_paid": {"$sum": "$payments.amount_paid"}}},
        {"$match": {"total_paid": {"$lt": PAYMENT_LIMIT}}},
        {"$project": {"_id": 0, "registration_number": 1, "full_name": 1, "total_paid": 1,
                      "payments_made": {"$size": "$payments"}}},
        {"$sort": {"total_paid": 1, "registration_number": 1}},
    ]
    print_table(list(db.students.aggregate(pipeline)),
                ["registration_number", "full_name", "payments_made", "total_paid"],
                f"Q9e - Students who paid less than {PAYMENT_LIMIT:,} RWF (incl. no payment)")


def main():
    client, db = get_database()
    try:
        modules = sorted(db.results.distinct("module_name"))
        students_aged_20_to_25(db)
        print("\nAvailable modules:", ", ".join(modules))
        module = ask_text("Enter module name", modules[0] if modules else "Database Management", modules or None)
        students_with_70_in_module(db, module)
        results_by_marks_desc(db)
        top_five_students(db)
        low_payers(db)
    except PyMongoError as exc:
        print(f"[ERROR] MongoDB error: {exc}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
