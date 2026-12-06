from contextlib import asynccontextmanager

from fastapi import FastAPI
from psycopg_pool import ConnectionPool

from app.api import concepts, invoices, statistics
from app.api.errors import register_error_handlers
from app.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool = ConnectionPool(settings.database_url, min_size=1, max_size=10, open=False)
    pool.open(wait=True, timeout=10)
    app.state.pool = pool
    yield  # wait while conn is open
    pool.close()  # 'exit' from context manager


app = FastAPI(title="Energy Billing API", lifespan=lifespan)
register_error_handlers(app)

app.include_router(invoices.router)
app.include_router(concepts.router)
app.include_router(statistics.router)
