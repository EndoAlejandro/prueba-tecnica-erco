"""FastAPI application: creates the app, the connection pool and the routes.

Run it with ``uvicorn app.main:app --reload`` and open ``/docs``.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from psycopg_pool import ConnectionPool

from app.api import concepts, invoices, statistics
from app.api.errors import register_error_handlers
from app.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Open the connection pool when the app starts and close it at shutdown.

    Args:
        app: The FastAPI application. The pool is stored in ``app.state.pool``.
    """
    pool = ConnectionPool(settings.database_url, min_size=1, max_size=10, open=False)
    pool.open(wait=True, timeout=10)
    app.state.pool = pool
    yield  # wait while conn is open
    pool.close()  # 'exit' from context manager


app = FastAPI(
    title="Energy Billing API",
    description="Energy invoice calculation (EA, EC, EE1 and EE2) and consumption statistics.",
    lifespan=lifespan,
)
register_error_handlers(app)

app.include_router(invoices.router)
app.include_router(concepts.router)
app.include_router(statistics.router)
