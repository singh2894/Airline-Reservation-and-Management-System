import os
import mysql.connector
from mysql.connector import Error

# ─────────────────────────────────────────────
#  DATABASE CONFIG — change these to yours
# ─────────────────────────────────────────────
DB_CONFIG = {
    "host":     os.environ.get("DB_HOST", "localhost"),
    "user":     os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),
    "database": os.environ.get("DB_NAME", "Airline")
}

def get_connection():
    """Return a new MySQL connection."""
    return mysql.connector.connect(**DB_CONFIG)

def run_query(sql, params=None, fetch=False):
    """
    Execute a single SQL statement.
    - fetch=True  → returns list of dicts (SELECT)
    - fetch=False → returns rows affected (INSERT/UPDATE/DELETE)
    """
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(sql, params or ())
        if fetch:
            result = cursor.fetchall()
            return result
        else:
            conn.commit()
            return cursor.rowcount
    except Error as e:
        conn.rollback()
        raise e
    finally:
        cursor.close()
        conn.close()

# ─────────────────────────────────────────────
#  APPLICATION CODE
# ─────────────────────────────────────────────
if __name__ == "__main__":
    print("Running on http://127.0.0.1:5000/ (Press CTRL+C to quit)")
