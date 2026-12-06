"""Load the csv files from data/ into the database"""

import csv
import logging
from pathlib import Path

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


def read_rows(file_path: Path) -> list[tuple]:
    with open(file_path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        next(reader)  # skip header
        # empty values (like cdi in tariffs) are saved as NULL
        return [tuple(value if value != "" else None for value in row) for row in reader]


def load_table(cur, table: str, columns: list[str]) -> int:
    rows = read_rows(DATA_DIR / f"{table}.csv")
    placeholders = ", ".join(["%s"] * len(columns))
    query = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})"
    cur.executemany(query, rows)
    return len(rows)


def main() -> None:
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
