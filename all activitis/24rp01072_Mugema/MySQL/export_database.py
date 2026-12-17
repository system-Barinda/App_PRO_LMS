"""
Export the college_management database to college_management.sql
(submission instruction 9) using XAMPP's mysqldump.

Alternative: phpMyAdmin -> college_management -> Export -> Go.
"""
import os
import shutil
import subprocess
from pathlib import Path

from db_config import DATABASE_NAME, DB_CONFIG

OUTPUT = Path(__file__).resolve().parent / f"{DATABASE_NAME}.sql"
CANDIDATES = [r"C:\xampp\mysql\bin\mysqldump.exe", shutil.which("mysqldump")]


def main():
    mysqldump = next((p for p in CANDIDATES if p and Path(p).exists()), None)
    if mysqldump is None:
        print("[ERROR] mysqldump not found. Use phpMyAdmin -> Export instead.")
        return
    cmd = [mysqldump, "-h", DB_CONFIG["host"], "-P", str(DB_CONFIG["port"]), "-u", DB_CONFIG["user"],
           "--routines", "--databases", DATABASE_NAME, f"--result-file={OUTPUT}"]
    env = dict(os.environ)
    if DB_CONFIG["password"]:
        env["MYSQL_PWD"] = DB_CONFIG["password"]  # keeps the password off the command line
    result = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if result.returncode == 0:
        print(f"Database exported to {OUTPUT}")
    else:
        print(f"[ERROR] mysqldump failed: {result.stderr.strip()}")


if __name__ == "__main__":
    main()
