"""
MySQL (XAMPP / MariaDB) connection settings shared by all Section A programs.

XAMPP's default account is root with an empty password. If you set a
password, put it in the MYSQL_PASSWORD environment variable instead of
writing it in this file (submission instruction 13).
"""
import os
import sys

import mysql.connector
from mysql.connector import errorcode

DB_CONFIG = {
    "host": os.environ.get("MYSQL_HOST", "localhost"),
    "port": int(os.environ.get("MYSQL_PORT", "3306")),
    "user": os.environ.get("MYSQL_USER", "root"),
    "password": os.environ.get("MYSQL_PASSWORD", ""),
}
DATABASE_NAME = "college_management"
TABLES = ["departments", "students", "results", "payments"]


def get_connection(database=DATABASE_NAME):
    """Open a connection to the XAMPP MySQL server (optionally to a database).

    Exits with a clear message if the connection fails.
    """
    try:
        params = dict(DB_CONFIG)
        if database:
            params["database"] = database
        return mysql.connector.connect(**params)
    except mysql.connector.Error as err:
        if err.errno == errorcode.ER_ACCESS_DENIED_ERROR:
            print("[ERROR] Access denied: check MYSQL_USER / MYSQL_PASSWORD.")
        elif err.errno == errorcode.ER_BAD_DB_ERROR:
            print(f"[ERROR] Database '{database}' does not exist. Run q2_create_database_tables.py first.")
        elif err.errno in (2003, 2005):
            print(f"[ERROR] Cannot reach MySQL at {DB_CONFIG['host']}:{DB_CONFIG['port']}. "
                  "Start MySQL in the XAMPP Control Panel.")
        else:
            print(f"[ERROR] MySQL error {err.errno}: {err.msg}")
    sys.exit(1)
