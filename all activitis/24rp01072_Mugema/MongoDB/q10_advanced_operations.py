"""
Question 10: Document Modification and Advanced Database Operations
  a) Change a student's department using the registration number
  b) Update a student's marks in a specified module
  c) Delete a student and all associated result and payment documents
  d) Academic report with $lookup
  e) Financial report (tuition fee 300,000 RWF)
  f) Practice collection test_records: insert, then drop()

Press Enter at any prompt to accept the default shown in [brackets].
Run q8_insert_retrieve.py again to restore deleted sample data.
"""
import re

from pymongo.errors import PyMongoError

from db_config import get_database
from helpers import ask_number, ask_text, ask_yes_no, print_table
from sample_data import TUITION_FEE

REG_PATTERN = re.compile(r"^\d{2}RP\d{5}$")


def ask_registration(db, prompt, default):
    """Ask for a registration number until a valid, existing one is entered."""
    while True:
        reg = ask_text(prompt, default).upper()
        if not REG_PATTERN.match(reg):
            print("  Format must be like 24RP00001.")
            continue
        student = db.students.find_one({"registration_number": reg})
        if student is None:
            print(f"  No student with registration number {reg}.")
            continue
        return student


def change_department(db):  # Q10a
    print("\n=== Q10a - Change a student's department ===")
    student = ask_registration(db, "Registration number", "24RP00002")
    departments = {d["department_id"]: d["department_name"] for d in db.departments.find()}
    current = departments.get(student["department_id"], "?")
    print(f"  {student['full_name']} is currently in {current} (id {student['department_id']})")
    for dep_id, name in sorted(departments.items()):
        print(f"    {dep_id}. {name}")
    default_new = next((d for d in sorted(departments) if d != student["department_id"]), student["department_id"])
    new_dep = ask_number("New department id", default_new, min(departments), max(departments))
    if new_dep not in departments:
        print("  Department does not exist; nothing changed.")
        return
    result = db.students.update_one({"registration_number": student["registration_number"]},
                                    {"$set": {"department_id": new_dep}})
    print(f"  Matched {result.matched_count}, modified {result.modified_count}: "
          f"{student['full_name']} -> {departments[new_dep]}")


def update_marks(db):  # Q10b
    print("\n=== Q10b - Update examination marks ===")
    student = ask_registration(db, "Registration number", "24RP00007")
    results = list(db.results.find({"student_id": student["student_id"]}, {"_id": 0}))
    print_table(results, ["module_name", "marks"], f"Current results of {student['full_name']}")
    modules = [r["module_name"] for r in results]
    if not modules:
        return
    module = ask_text("Module name", modules[0], modules)
    marks = ask_number("New marks (0-100)", 75, 0, 100, float)
    result = db.results.update_one({"student_id": student["student_id"], "module_name": module},
                                   {"$set": {"marks": marks}})
    print(f"  Matched {result.matched_count}, modified {result.modified_count}.")


def delete_student(db):  # Q10c
    print("\n=== Q10c - Delete a student and related documents ===")
    student = ask_registration(db, "Registration number", "24RP00020")
    sid = student["student_id"]
    n_results = db.results.count_documents({"student_id": sid})
    n_payments = db.payments.count_documents({"student_id": sid})
    print(f"  {student['full_name']} has {n_results} result(s) and {n_payments} payment(s).")
    if not ask_yes_no("  Delete this student and all related documents?", "y"):
        print("  Cancelled.")
        return
    # Children first, then the parent, so no orphan results/payments are ever left behind
    r = db.results.delete_many({"student_id": sid})
    p = db.payments.delete_many({"student_id": sid})
    s = db.students.delete_one({"student_id": sid})
    print(f"  Deleted {s.deleted_count} student, {r.deleted_count} result(s), {p.deleted_count} payment(s).")


def academic_report(db):  # Q10d
    pipeline = [
        {"$lookup": {"from": "students", "localField": "student_id",
                     "foreignField": "student_id", "as": "student"}},
        {"$unwind": "$student"},
        {"$lookup": {"from": "departments", "localField": "student.department_id",
                     "foreignField": "department_id", "as": "department"}},
        {"$unwind": {"path": "$department", "preserveNullAndEmptyArrays": True}},
        {"$project": {"_id": 0, "full_name": "$student.full_name",
                      "registration_number": "$student.registration_number",
                      "department_name": {"$ifNull": ["$department.department_name", "N/A"]},
                      "module_name": 1, "marks": 1}},
        {"$sort": {"registration_number": 1, "module_name": 1}},
    ]
    print_table(list(db.results.aggregate(pipeline)),
                ["full_name", "registration_number", "department_name", "module_name", "marks"],
                "Q10d - Academic report ($lookup)")


def financial_report(db):  # Q10e
    pipeline = [
        {"$lookup": {"from": "departments", "localField": "department_id",
                     "foreignField": "department_id", "as": "department"}},
        {"$lookup": {"from": "payments", "localField": "student_id",
                     "foreignField": "student_id", "as": "payments"}},
        {"$addFields": {"total_paid": {"$sum": "$payments.amount_paid"}}},
        {"$project": {"_id": 0, "full_name": 1, "registration_number": 1,
                      "department_name": {"$ifNull": [{"$first": "$department.department_name"}, "N/A"]},
                      "total_paid": 1,
                      "outstanding_balance": {"$max": [0, {"$subtract": [TUITION_FEE, "$total_paid"]}]}}},
        {"$sort": {"outstanding_balance": -1, "registration_number": 1}},
    ]
    rows = list(db.students.aggregate(pipeline))
    print_table(rows, ["full_name", "registration_number", "department_name", "total_paid", "outstanding_balance"],
                f"Q10e - Financial report (tuition fee {TUITION_FEE:,} RWF)")
    if rows:
        print(f"Total collected: {sum(r['total_paid'] for r in rows):,} RWF | "
              f"Total outstanding: {sum(r['outstanding_balance'] for r in rows):,} RWF")


def practice_collection(db):  # Q10f
    print("\n=== Q10f - Practice collection test_records ===")
    test = db["test_records"]
    test.insert_many([
        {"record_id": 1, "description": "First test document"},
        {"record_id": 2, "description": "Second test document"},
        {"record_id": 3, "description": "Third test document"},
    ])
    print_table(list(test.find({}, {"_id": 0})), ["record_id", "description"], "Documents in test_records")
    test.drop()
    exists = "test_records" in db.list_collection_names()
    print(f"  test_records dropped. Still exists? {exists}")


def main():
    client, db = get_database()
    try:
        change_department(db)
        update_marks(db)
        delete_student(db)
        academic_report(db)
        financial_report(db)
        practice_collection(db)
    except PyMongoError as exc:
        print(f"[ERROR] MongoDB error: {exc}")
    except KeyboardInterrupt:
        print("\nCancelled by user.")
    finally:
        client.close()


if __name__ == "__main__":
    main()
