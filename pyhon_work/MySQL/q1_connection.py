"""
Question 1: Database Environment Preparation
  a) Install XAMPP and start MySQL from the XAMPP Control Panel
  b) Install and test the driver     ->  pip install mysql-connector-python
  c) Connect to the XAMPP server and handle connection errors
"""
import mysql.connector
from mysql.connector import errorcode

from db_config import DB_CONFIG


def main():
    print(f"MySQL Connector/Python version: {mysql.connector.__version__}")  # Q1b
    connection = None
    try:
        connection = mysql.connector.connect(**DB_CONFIG)                   # Q1c
        if connection.is_connected():
            cursor = connection.cursor()
            cursor.execute("SELECT VERSION()")
            print(f"Connected successfully to server version {cursor.fetchone()[0]} "
                  f"at {DB_CONFIG['host']}:{DB_CONFIG['port']}")
            cursor.close()
    except mysql.connector.Error as err:
        if err.errno == errorcode.ER_ACCESS_DENIED_ERROR:
            print("[ERROR] Wrong username or password.")
        elif err.errno in (2003, 2005):
            print("[ERROR] MySQL server is not running. Start it in the XAMPP Control Panel.")
        else:
            print(f"[ERROR] {err}")
    finally:
        if connection is not None and connection.is_connected():
            connection.close()
            print("Connection closed.")


if __name__ == "__main__":
    main()
