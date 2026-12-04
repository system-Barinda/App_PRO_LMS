"""
Question 3: Data Insertion and Retrieval
  a) 5 departments          b) 20 students in different departments
  c) 3 results per student  d) 20+ tuition payments
  e) SELECT and display all records from the four tables

Run q2_create_database_tables.py first. Existing rows are removed first
so the program can be run several times (all inside one transaction).
"""
import mysql.connector

from db_config import get_connection
from helpers import print_table
from sample_data import DEPARTMENTS, PAYMENTS, RESULTS, STUDENTS

INSERTS = [
    ("departments", "INSERT INTO departments (department_id, department_name, location) VALUES (%s, %s, %s)",
     DEPARTMENTS),
    ("students", "INSERT INTO students (student_id, registration_number, full_name, gender, age, department_id) "
                 "VALUES (%s, %s, %s, %s, %s, %s)", STUDENTS),
    ("results", "INSERT INTO results (result_id, student_id, module_name, marks) VALUES (%s, %s, %s, %s)",
     RESULTS),
    ("payments", "INSERT INTO payments (payment_id, student_id, amount_paid, payment_date) VALUES (%s, %s, %s, %s)",
     PAYMENTS),
]

SELECTS = {
    "departments": ("SELECT department_id, department_name, location FROM departments ORDER BY department_id",
                    ["department_id", "department_name", "location"]),
    "students": ("SELECT student_id, registration_number, full_name, gender, age, department_id "
                 "FROM students ORDER BY student_id",
                 ["student_id", "registration_number", "full_name", "gender", "age", "department_id"]),
    "results": ("SELECT result_id, student_id, module_name, marks FROM results ORDER BY result_id",
                ["result_id", "student_id", "module_name", "marks"]),
    "payments": ("SELECT payment_id, student_id, amount_paid, payment_date FROM payments ORDER BY payment_id",
                 ["payment_id", "student_id", "amount_paid", "payment_date"]),
}


def insert_all(connection):
    cursor = connection.cursor()
    try:
        connection.commit()  # close any implicit read transaction; autocommit is off, so the steps below form one transaction
        for table in ("payments", "results", "students", "departments"):  # children first
            cursor.execute(f"DELETE FROM {table}")
        for table, sql, rows in INSERTS:                                    # Q3 a-d (parameterized)
            cursor.executemany(sql, rows)
            print(f"Inserted {cursor.rowcount} rows into '{table}'")
        connection.commit()
    except mysql.connector.Error:
        connection.rollback()
        raise
    finally:
        cursor.close()


def display_all(connection):                                               # Q3e
    cursor = connection.cursor(dictionary=True)
    for table, (sql, columns) in SELECTS.items():
        cursor.execute(sql)
        print_table(cursor.fetchall(), columns, f"All records in '{table}'")
    cursor.close()


def main():
    connection = get_connection()
    try:
        insert_all(connection)
        display_all(connection)
    except mysql.connector.IntegrityError as err:
        print(f"[ERROR] Data integrity rule violated, nothing was saved: {err.msg}")
    except mysql.connector.Error as err:
        print(f"[ERROR] {err}")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
