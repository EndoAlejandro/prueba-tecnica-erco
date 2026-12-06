"""Load the csv files of ``data/`` into the database.

Usage, from the root of the project::

    python -m scripts.load_data

Inside docker compose::

    docker compose exec api python -m scripts.load_data

All the tables are emptied first, so the script can be run more than once. It
runs in a single transaction: if something fails nothing is saved.

The files are sent with ``COPY``, the bulk load command of PostgreSQL. It
streams the whole file in one command instead of one ``INSERT`` per row, so it
keeps being fast with big files.
"""

import logging
from pathlib import Path

import psycopg

from app.db import get_connection

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# size of each piece of the file sent to COPY
CHUNK_SIZE = 64 * 1024

# order matters because of the foreign keys
TABLES = {
    "services": ["id_service", "id_market", "cdi", "voltage_level"],
    "records": ["id_record", "id_service", "record_timestamp"],
    "consumption": ["id_record", "value"],
    "injection": ["id_record", "value"],
    "tariffs": ["id_market", "voltage_level", "cdi", "g", "t", "d", "r", "c", "p", "cu"],
    "xm_data_hourly_per_agent": ["record_timestamp", "value"],
}


def load_table(cur: psycopg.Cursor, table: str, columns: list[str]) -> int:
    """Copy ``data/<table>.csv`` into the table.

    In csv format ``COPY`` saves the empty values as NULL (for example the cdi
    of some tariffs) and skips the header line.

    Args:
        cur: Cursor of the open transaction.
        table: Name of the table and of the csv file.
        columns: Columns in the same order as in the csv file.

    Returns:
        Number of inserted rows.
    """
    query = f"COPY {table} ({', '.join(columns)}) FROM STDIN WITH (FORMAT csv, HEADER true)"
    with open(DATA_DIR / f"{table}.csv", "rb") as file, cur.copy(query) as copy:
        while chunk := file.read(CHUNK_SIZE):
            copy.write(chunk)
    return cur.rowcount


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
