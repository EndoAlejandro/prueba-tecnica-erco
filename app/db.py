"""Database connections for scripts and for the API."""

from collections.abc import Iterator

import psycopg
from fastapi import Request

from app.config import settings


def get_connection() -> psycopg.Connection:
    """Open a new connection to the database.

    Meant for scripts that run once, like ``scripts.load_data``. The API uses
    the connection pool through ``get_db`` instead.

    Returns:
        An open connection. Use it in a ``with`` block so it is committed and
        closed at the end.
    """
    return psycopg.connect(settings.database_url, connect_timeout=5)


def get_db(request: Request) -> Iterator[psycopg.Connection]:
    """FastAPI dependency that lends a connection from the pool.

    The pool is created in ``app.main.lifespan``. The connection goes back to
    the pool when the request ends.

    Args:
        request: Current request, used to reach ``app.state.pool``.

    Yields:
        A connection for the duration of the request.
    """
    with request.app.state.pool.connection() as conn:
        yield conn
