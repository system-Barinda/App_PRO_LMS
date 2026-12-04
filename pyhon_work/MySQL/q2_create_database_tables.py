"""
Question 2: Database and Table Creation
  a) Create the database college_management
  b) Create the four tables with suitable data types and sizes
  c) Primary keys, foreign keys, unique constraints and CHECK validation rules
"""
import mysql.connector

from db_config import DATABASE_NAME, get_connection

TABLE_DEFINITIONS = {
    "departments": """
        CREATE TABLE IF NOT EXISTS departments (
            department_id   INT UNSIGNED NOT NULL AUTO_INCREMENT,
            department_name VARCHAR(100) NOT NULL,
            location        VARCHAR(100) NOT NULL,
            CONSTRAINT pk_departments PRIMARY KEY (department_id),
            CONSTRAINT uq_department_name UNIQUE (department_name)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    "students": """
        CREATE TABLE IF NOT EXISTS students (
            student_id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
            registration_number VARCHAR(20)  NOT NULL,
            full_name           VARCHAR(100) NOT NULL,
            gender              ENUM('Male', 'Female') NOT NULL,
            age                 TINYINT UNSIGNED NOT NULL,
            department_id       INT UNSIGNED NOT NULL,
            CONSTRAINT pk_students PRIMARY KEY (student_id),
            CONSTRAINT uq_registration_number UNIQUE (registration_number),
            CONSTRAINT chk_student_age CHECK (age BETWEEN 15 AND 60),
            CONSTRAINT chk_full_name CHECK (CHAR_LENGTH(full_name) >= 3),
            CONSTRAINT fk_students_department FOREIGN KEY (department_id)
                REFERENCES departments (department_id)
                ON UPDATE CASCADE ON DELETE RESTRICT
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    "results": """
        CREATE TABLE IF NOT EXISTS results (
            result_id   INT UNSIGNED NOT NULL AUTO_INCREMENT,
            student_id  INT UNSIGNED NOT NULL,
            module_name VARCHAR(100) NOT NULL,
            marks       DECIMAL(5,2) NOT NULL,
            CONSTRAINT pk_results PRIMARY KEY (result_id),
            CONSTRAINT uq_student_module UNIQUE (student_id, module_name),
            CONSTRAINT chk_marks CHECK (marks BETWEEN 0 AND 100),
            CONSTRAINT fk_results_student FOREIGN KEY (student_id)
                REFERENCES students (student_id)
                ON UPDATE CASCADE ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    "payments": """
        CREATE TABLE IF NOT EXISTS payments (
            payment_id   INT UNSIGNED NOT NULL AUTO_INCREMENT,
            student_id   INT UNSIGNED NOT NULL,
            amount_paid  DECIMAL(10,2) NOT NULL,
            payment_date DATE NOT NULL,
            CONSTRAINT pk_payments PRIMARY KEY (payment_id),
            CONSTRAINT chk_amount_paid CHECK (amount_paid > 0),
            CONSTRAINT fk_payments_student FOREIGN KEY (student_id)
                REFERENCES students (student_id)
                ON UPDATE CASCADE ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
}


def main():
    connection = get_connection(database=None)
    cursor = connection.cursor()
    try:
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DATABASE_NAME} "
                       "CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci")          # Q2a
        cursor.execute(f"USE {DATABASE_NAME}")
        print(f"Database '{DATABASE_NAME}' is ready.")

        for name, ddl in TABLE_DEFINITIONS.items():                                   # Q2b, Q2c
            cursor.execute(ddl)
            print(f"  Table '{name}' created (or already exists).")

        cursor.execute("SHOW TABLES")
        print("\nTables:", ", ".join(row[0] for row in cursor.fetchall()))
        for name in TABLE_DEFINITIONS:
            cursor.execute(f"DESCRIBE {name}")
            print(f"\nStructure of {name}:")
            for field, col_type, null, key, default, extra in cursor.fetchall():
                if isinstance(col_type, (bytes, bytearray)):
                    col_type = col_type.decode()
                print(f"  {field:<20} {col_type:<24} NULL={null:<3} KEY={key:<3} {extra}")
    except mysql.connector.Error as err:
        print(f"[ERROR] {err}")
    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    main()
