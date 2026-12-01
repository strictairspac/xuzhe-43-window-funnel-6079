import os

from sqlalchemy import URL


PROJECT = os.environ["COMPOSE_PROJECT_NAME"]
JWT_SECRET = os.environ["JWT_SECRET"]
REDIS_URL = os.environ["REDIS_URL"]
SEED_DEMO = os.getenv("SEED_DEMO", "true").lower() == "true"
DEMO_PASSWORD = os.environ["DEMO_PASSWORD"]
CLEANUP_WINDOW_DAYS = max(1, int(os.getenv("CLEANUP_WINDOW_DAYS", "1")))
CLEANUP_TICK_SECONDS = max(1.0, float(os.getenv("CLEANUP_TICK_SECONDS", "5")))
if len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET must contain at least 32 characters")

DATABASE = URL.create(
    os.environ["DB_DRIVER"],
    username=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    host=os.getenv("DB_HOST", "db"),
    database=os.environ["DB_NAME"],
)
