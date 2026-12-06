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


@pytest.fixture
def client(conn):
    # conn is only here to skip when the database is not running
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client
