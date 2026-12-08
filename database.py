
import sqlite3
from pathlib import Path
from contextlib import contextmanager

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "accommotrack.db"


@contextmanager
def get_connection(db_path=None):
    """Open a secure SQLite database connection."""
    connection = sqlite3.connect(
        str(db_path or DB_PATH),
        timeout=10
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def initialize_database(db_path=None):
    """Create the database using the SQL schema."""
    schema_path = BASE_DIR / "schema.sql"

    with get_connection(db_path) as connection:
        connection.executescript(
            schema_path.read_text(encoding="utf-8")
        )


def fetch_all(query, parameters=(), db_path=None):
    """Retrieve multiple database records."""
    with get_connection(db_path) as connection:
        return connection.execute(
            query, parameters
        ).fetchall()


def fetch_one(query, parameters=(), db_path=None):
    """Retrieve a single database record."""
    with get_connection(db_path) as connection:
        return connection.execute(
            query, parameters
        ).fetchone()


def execute_query(query, parameters=(), db_path=None):
    """Execute a database modification."""
    with get_connection(db_path) as connection:
        cursor = connection.execute(query, parameters)
        return cursor.lastrowid
