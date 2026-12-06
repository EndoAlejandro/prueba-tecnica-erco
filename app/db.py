import psycopg
from fastapi import Request

from app.config import settings


def get_connection() -> psycopg.Connection:
    return psycopg.connect(settings.database_url, connect_timeout=5)


def get_db(request: Request):
    """FastAPI dependency, takes a connection from the pool created in main.py"""
    with request.app.state.pool.connection() as conn:
        yield conn
