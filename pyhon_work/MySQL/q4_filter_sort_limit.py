"""
Question 4: Data Filtering, Sorting and Limiting
  a) Students aged between 20 and 25
  b) Students with at least 70 marks in a specified module
  c) Results in descending order of marks
  d) Five best-performing students by average marks
  e) Students whose total payments are below 150,000 RWF (including non-payers)
"""
import mysql.connector

from db_config import get_connection
from helpers import ask_text, print_table

PAYMENT_LIMIT = 150000


def run(cursor, sql, params, columns, title):
    cursor.execute(sql, params)
    print_table(cursor.fetchall(), columns, title)


def main():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        # Q4a
        run(cursor,
            "SELECT registration_number, full_name, gender, age, department_id "
            "FROM students WHERE age BETWEEN %s AND %s ORDER BY age, registration_number",
            (20, 25), ["registration_number", "full_name", "gender", "age", "department_id"],
            "Q4a - Students aged between 20 and 25")

        # Q4b
        cursor.execute("SELECT DISTINCT module_name FROM results ORDER BY module_name")
        modules = [row["module_name"] for row in cursor.fetchall()]
        print("\nAvailable modules:", ", ".join(modules))
        module = ask_text("Enter module name", modules[0] if modules else "Database Management", modules or None)
        run(cursor,
            "SELECT s.registration_number, s.full_name, r.module_name, r.marks "
            "FROM results r INNER JOIN students s ON s.student_id = r.student_id "
            "WHERE r.module_name = %s AND r.marks >= %s ORDER BY r.marks DESC",
            (module, 70), ["registration_number", "full_name", "module_name", "marks"],
            f"Q4b - Students with at least 70 marks in '{module}'")

        # Q4c
        run(cursor,
            "SELECT result_id, student_id, module_name, marks FROM results ORDER BY marks DESC, student_id",
            (), ["result_id", "student_id", "module_name", "marks"],
            "Q4c - Examination results (highest marks first)")

        # Q4d
        cursor.execute(
            "SELECT s.registration_number, s.full_name, COUNT(r.result_id) AS modules, "
            "ROUND(AVG(r.marks), 2) AS average_marks "
            "FROM students s INNER JOIN results r ON r.student_id = s.student_id "
            "GROUP BY s.student_id, s.registration_number, s.full_name "
            "ORDER BY average_marks DESC LIMIT %s", (5,))
        rows = cursor.fetchall()
        for rank, row in enumerate(rows, start=1):
            row["rank"] = rank
        print_table(rows, ["rank", "registration_number", "full_name", "modules", "average_marks"],
                    "Q4d - Five best-performing students")

        # Q4e - LEFT JOIN keeps students with no payments; COALESCE turns NULL into 0
        run(cursor,
            "SELECT s.registration_number, s.full_name, COUNT(p.payment_id) AS payments_made, "
            "COALESCE(SUM(p.amount_paid), 0) AS total_paid "
            "FROM students s LEFT JOIN payments p ON p.student_id = s.student_id "
            "GROUP BY s.student_id, s.registration_number, s.full_name "
            "HAVING total_paid < %s ORDER BY total_paid, s.registration_number",
            (PAYMENT_LIMIT,), ["registration_number", "full_name", "payments_made", "total_paid"],
            f"Q4e - Students who paid less than {PAYMENT_LIMIT:,} RWF (incl. no payment)")
    except mysql.connector.Error as err:
        print(f"[ERROR] {err}")
    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    main()
