import os
from pathlib import Path
import mysql.connector
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def get_db_connection(use_database: bool = True):
    """Create and return a MySQL connection using .env configuration."""
    config = {
        "host": os.getenv("DB_HOST", "localhost"),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
    }
    if use_database:
        config["database"] = os.getenv("DB_NAME", "playtrack_db")
    return mysql.connector.connect(**config)


def get_dict_cursor(conn):
    """Return a dictionary cursor (dictionary=True) for the given connection."""
    return conn.cursor(dictionary=True)


def _execute_sql_file(cursor, filepath: Path) -> None:
    """Execute a .sql file, supporting DELIMITER directives for triggers."""
    delimiter = ";"
    buffer = []

    with filepath.open("r", encoding="utf-8") as f:
        for raw_line in f:
            stripped = raw_line.strip()
            if not stripped or stripped.startswith("--"):
                continue
            if stripped.upper().startswith("DELIMITER "):
                delimiter = stripped.split(None, 1)[1]
                continue

            buffer.append(raw_line)
            joined = "".join(buffer).strip()
            if joined.endswith(delimiter):
                statement = joined[: -len(delimiter)].strip()
                if statement:
                    cursor.execute(statement)
                buffer.clear()

    remaining = "".join(buffer).strip()
    if remaining:
        cursor.execute(remaining)


def init_db() -> None:
    """Execute database/schema.sql, triggers_views.sql, and seed.sql."""
    db_dir = BASE_DIR.parent / "database"
    sql_files = [
        db_dir / "schema.sql",
        db_dir / "triggers_views.sql",
        db_dir / "seed.sql",
    ]

    conn = get_db_connection(use_database=False)
    try:
        cursor = conn.cursor(dictionary=True)
        for sql_file in sql_files:
            _execute_sql_file(cursor, sql_file)
        conn.commit()
        cursor.close()
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")

