import pymysql
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# ── Create the database if it doesn't exist ──────────────────────────────────
def _ensure_database():
    conn = pymysql.connect(
        host="localhost",
        user="root",
        password="root",
        charset="utf8mb4",
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                "CREATE DATABASE IF NOT EXISTS ai_content_factory "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        conn.commit()
    finally:
        conn.close()

_ensure_database()

# ── SQLAlchemy engine ─────────────────────────────────────────────────────────
DATABASE_URL = "mysql+pymysql://root:root@localhost/ai_content_factory"

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
