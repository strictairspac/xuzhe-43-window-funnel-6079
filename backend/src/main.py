import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from scripts.seed_demo import seed
from src.config import SEED_DEMO
from src.database import engine
from src.domain.spec import TITLE
from src.http_support import database_error, request_metadata
from src.models import metadata
from src.repositories.users import ensure_system_user
from src.routes import auth, batches, cleanup, runs, system


def migrate():
    metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text(
            "ALTER TABLE input_batches ADD COLUMN IF NOT EXISTS "
            "retention varchar(16) NOT NULL DEFAULT 'active'"
        ))
        connection.execute(text(
            "CREATE INDEX IF NOT EXISTS inputs_retention ON input_batches (retention)"
        ))
    ensure_system_user()


@asynccontextmanager
async def lifespan(_app):
    migrate()
    if SEED_DEMO:
        try:
            seed()
        except Exception:
            logging.getLogger(__name__).exception("Could not install demo data")
    yield
    engine.dispose()


app = FastAPI(title=TITLE, lifespan=lifespan, docs_url=None, redoc_url=None)
app.middleware("http")(request_metadata)
app.add_exception_handler(SQLAlchemyError, database_error)
for section in (system, auth, batches, runs, cleanup):
    app.include_router(section.router)
