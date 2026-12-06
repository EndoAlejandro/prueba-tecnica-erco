import psycopg
import pytest

from app.db import get_connection


@pytest.fixture
def conn():
    # these tests use the local database loaded with scripts.load_data
    try:
        connection = get_connection()
    except psycopg.OperationalError:
        pytest.skip("database is not running")
    yield connection
    connection.close()
