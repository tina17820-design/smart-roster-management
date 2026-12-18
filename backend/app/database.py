import os

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./roster.db")


class Base(DeclarativeBase):
    pass


def make_session(url: str = DATABASE_URL):
    engine = create_engine(url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _fk_on(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")  # SQLite leaves this off by default

    return engine, sessionmaker(engine, expire_on_commit=False)


def init_db(engine):
    from app import models  # noqa: F401  (registers tables)
    Base.metadata.create_all(engine)
    # Tiny migration: add columns introduced after a database was first created.
    if "shift" not in {c["name"] for c in inspect(engine).get_columns("processes")}:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE processes ADD COLUMN shift VARCHAR NOT NULL DEFAULT 'GENERAL'"))
