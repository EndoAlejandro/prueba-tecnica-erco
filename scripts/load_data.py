"""Load the csv files of ``data/`` into the database.

Usage, from the root of the project::

    python -m scripts.load_data

Inside docker compose::

    docker compose exec api python -m scripts.load_data

All the tables are emptied first, so the script can be run more than once. It
runs in a single transaction: if something fails nothing is saved.
"""

import csv
import logging
from pathlib import Path

import psycopg

from app.db import get_connection

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# order matters because of the foreign keys
TABLES = {
    "services": ["id_service", "id_market", "cdi", "voltage_level"],
    "records": ["id_record", "id_service", "record_timestamp"],
    "consumption": ["id_record", "value"],
    "injection": ["id_record", "value"],
    "tariffs": ["id_market", "voltage_level", "cdi", "g", "t", "d", "r", "c", "p", "cu"],
    "xm_data_hourly_per_agent": ["record_timestamp", "value"],
}


def read_rows(file_path: Path) -> list[tuple[str | None, ...]]:
    """Read a csv file without its header.

    Args:
        file_path: Path of the csv file.

    Returns:
        One tuple per row with the values as text. Empty values become None,
        so they are saved as NULL (for example the cdi of some tariffs).
    """
    with open(file_path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        next(reader)  # skip header
        # empty values are saved as NULL
        return [tuple(value if value != "" else None for value in row) for row in reader]


def load_table(cur: psycopg.Cursor, table: str, columns: list[str]) -> int:
    """Insert all the rows of ``data/<table>.csv`` into the table.

    Args:
        cur: Cursor of the open transaction.
        table: Name of the table and of the csv file.
        columns: Columns in the same order as in the csv file.

    Returns:
        Number of inserted rows.
    """
    rows = read_rows(DATA_DIR / f"{table}.csv")
    placeholders = ", ".join(["%s"] * len(columns))
    query = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})"
    cur.executemany(query, rows)
    return len(rows)


def main() -> None:
    """Empty the tables and load all the csv files."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    # rollback in case of error
    with get_connection() as conn, conn.cursor() as cur:
        # clean everything first so the script can run more than once
        cur.execute(f"TRUNCATE {', '.join(TABLES)} RESTART IDENTITY CASCADE")
        for table, columns in TABLES.items():
            count = load_table(cur, table, columns)
            # only apply format if it's going to be shown
            logger.info("%s: %s rows", table, count)

    logger.info("data loaded")


if __name__ == "__main__":
    main()
