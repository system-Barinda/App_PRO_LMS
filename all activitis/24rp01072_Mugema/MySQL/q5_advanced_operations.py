"""
Question 5: Data Modification and Advanced Database Operations
  a) Transfer a student to another department using the registration number
  b) Modify a student's marks in a specified module
  c) Delete a student with their results and payments (referential integrity)
  d) Academic report with SQL JOINs
  e) Financial report (tuition fee 300,000 RWF)
  f) Practice table test_records: create, insert, DROP TABLE

Press Enter at any prompt to accept the default shown in [brackets].
Run q3_insert_retrieve.py again to restore deleted sample data.
"""
import re

import mysql.connector

from db_config import get_connection
from helpers import ask_number, ask_text, ask_yes_no, print_table
from sample_data import TUITION_FEE

REG_PATTERN = re.compile(r"^\d{2}RP\d{5}$")


def ask_registration(cursor, prompt, default):
    """Ask for a registration number until a valid, existing one is entered."""
    while True:
        reg = ask_text(prompt, default).upper()
        if not REG_PATTERN.match(reg):
            print("  Format must be like 24RP00001.")
            continue
        cursor.execute("SELECT student_id, registration_number, full_name, department_id "
                       "FROM students WHERE registration_number = %s", (reg,))
        student = cursor.fetchone()
        if student is None:
            print(f"  No student with registration number {reg}.")
            continue
        return student


def transfer_student(connection, cursor):  # Q5a
    print("\n=== Q5a - Transfer a student to another department ===")
    student = ask_registration(cursor, "Registration number", "24RP00002")
    cursor.execute("SELECT department_id, department_name FROM departments ORDER BY department_id")
    departments = {row["department_id"]: row["department_name"] for row in cursor.fetchall()}
    print(f"  {student['full_name']} is currently in {departments.get(student['department_id'])}")
    for dep_id, name in departments.items():
        print(f"    {dep_id}. {name}")
    default_new = next((d for d in departments if d != student["department_id"]), student["department_id"])
    new_dep = ask_number("New department id", default_new, min(departments), max(departments))
    if new_dep not in departments:
        print("  Department does not exist; nothing changed.")
        return
    cursor.execute("UPDATE students SET department_id = %s WHERE registration_number = %s",
                   (new_dep, student["registration_number"]))
    connection.commit()
    print(f"  {cursor.rowcount} row(s) updated: {student['full_name']} -> {departments[new_dep]}")


def modify_marks(connection, cursor):  # Q5b
    print("\n=== Q5b - Modify examination marks ===")
    student = ask_registration(cursor, "Registration number", "24RP00007")
    cursor.execute("SELECT module_name, marks FROM results WHERE student_id = %s ORDER BY module_name",
                   (student["student_id"],))
    results = cursor.fetchall()
    print_table(results, ["module_name", "marks"], f"Current results of {student['full_name']}")
    modules = [r["module_name"] for r in results]
    if not modules:
        return
    module = ask_text("Module name", modules[0], modules)
    marks = ask_number("New marks (0-100)", 75, 0, 100, float)
    cursor.execute("UPDATE results SET marks = %s WHERE student_id = %s AND module_name = %s",
                   (marks, student["student_id"], module))
    connection.commit()
    print(f"  {cursor.rowcount} row(s) updated.")


def delete_student(connection, cursor):  # Q5c
    print("\n=== Q5c - Delete a student and related records ===")
    student = ask_registration(cursor, "Registration number", "24RP00020")
    sid = student["student_id"]
    cursor.execute("SELECT (SELECT COUNT(*) FROM results WHERE student_id = %s) AS n_results, "
                   "(SELECT COUNT(*) FROM payments WHERE student_id = %s) AS n_payments", (sid, sid))
    counts = cursor.fetchone()
    print(f"  {student['full_name']} has {counts['n_results']} result(s) and {counts['n_payments']} payment(s).")
    if not ask_yes_no("  Delete this student and all related records?", "y"):
        print("  Cancelled.")
        return
    try:
        # One transaction: child rows first, then the student. If any step fails, nothing is deleted.
        # (The foreign keys also have ON DELETE CASCADE as a second safety net.)
        connection.commit()  # close any implicit read transaction; autocommit is off, so the steps below form one transaction
        cursor.execute("DELETE FROM results WHERE student_id = %s", (sid,))
        n_results = cursor.rowcount
        cursor.execute("DELETE FROM payments WHERE student_id = %s", (sid,))
        n_payments = cursor.rowcount
        cursor.execute("DELETE FROM students WHERE student_id = %s", (sid,))
        n_students = cursor.rowcount
        connection.commit()
        print(f"  Deleted {n_students} student, {n_results} result(s), {n_payments} payment(s).")
    except mysql.connector.Error as err:
        connection.rollback()
        print(f"  [ERROR] Delete rolled back: {err}")


def academic_report(cursor):  # Q5d
    cursor.execute(
        "SELECT s.full_name, s.registration_number, d.department_name, r.module_name, r.marks "
        "FROM students s "
        "INNER JOIN departments d ON d.department_id = s.department_id "
        "INNER JOIN results r ON r.student_id = s.student_id "
        "ORDER BY s.registration_number, r.module_name")
    print_table(cursor.fetchall(),
                ["full_name", "registration_number", "department_name", "module_name", "marks"],
                "Q5d - Academic report (JOIN)")


def financial_report(cursor):  # Q5e
    cursor.execute(
        "SELECT s.full_name, s.registration_number, d.department_name, "
        "COALESCE(SUM(p.amount_paid), 0) AS total_paid, "
        "GREATEST(%s - COALESCE(SUM(p.amount_paid), 0), 0) AS outstanding_balance "
        "FROM students s "
        "INNER JOIN departments d ON d.department_id = s.department_id "
        "LEFT JOIN payments p ON p.student_id = s.student_id "
        "GROUP BY s.student_id, s.full_name, s.registration_number, d.department_name "
        "ORDER BY outstanding_balance DESC, s.registration_number", (TUITION_FEE,))
    rows = cursor.fetchall()
    print_table(rows, ["full_name", "registration_number", "department_name", "total_paid", "outstanding_balance"],
                f"Q5e - Financial report (tuition fee {TUITION_FEE:,} RWF)")
    if rows:
        print(f"Total collected: {sum(r['total_paid'] for r in rows):,.0f} RWF | "
              f"Total outstanding: {sum(r['outstanding_balance'] for r in rows):,.0f} RWF")


def practice_table(connection, cursor):  # Q5f
    print("\n=== Q5f - Practice table test_records ===")
    cursor.execute("CREATE TABLE IF NOT EXISTS test_records ("
                   " record_id INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,"
                   " description VARCHAR(100) NOT NULL) ENGINE=InnoDB")
    cursor.executemany("INSERT INTO test_records (description) VALUES (%s)",
                       [("First test record",), ("Second test record",), ("Third test record",)])
    connection.commit()
    cursor.execute("SELECT record_id, description FROM test_records")
    print_table(cursor.fetchall(), ["record_id", "description"], "Rows in test_records")
    cursor.execute("DROP TABLE test_records")
    cursor.execute("SHOW TABLES LIKE %s", ("test_records",))
    print(f"  test_records dropped. Still exists? {cursor.fetchone() is not None}")


def main():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        transfer_student(connection, cursor)
        modify_marks(connection, cursor)
        delete_student(connection, cursor)
        academic_report(cursor)
        financial_report(cursor)
        practice_table(connection, cursor)
    except mysql.connector.Error as err:
        connection.rollback()
        print(f"[ERROR] {err}")
    except KeyboardInterrupt:
        print("\nCancelled by user.")
    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    main()
