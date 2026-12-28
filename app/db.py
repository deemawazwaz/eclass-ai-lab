import os

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import sessionmaker

from app.models import Announcement, Base, CalendarEvent, InstructorProfile


def database_url():
    url = os.getenv("DATABASE_URL", "sqlite:///./eclass.db")
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def make_engine(url):
    args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine = create_engine(url, connect_args=args, pool_pre_ping=True)
    if url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def enable_foreign_keys(connection, _record):
            connection.execute("PRAGMA foreign_keys=ON")
    return engine


engine = make_engine(database_url())
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def migrate(target=engine):
    # Additive, versioned migrations. Existing courses, sessions and grades are untouched.
    with target.begin() as conn:
        conn.execute(text("CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY)"))
        applied = conn.execute(text("SELECT version FROM schema_migrations WHERE version=1")).first()
        if not applied:
            Base.metadata.create_all(conn)
            conn.execute(text("INSERT INTO schema_migrations(version) VALUES (1)"))
        campus_applied = conn.execute(text("SELECT version FROM schema_migrations WHERE version=2")).first()
        if not campus_applied:
            Announcement.__table__.create(conn, checkfirst=True)
            CalendarEvent.__table__.create(conn, checkfirst=True)
            conn.execute(text("INSERT INTO schema_migrations(version) VALUES (2)"))
        profiles_applied = conn.execute(text("SELECT version FROM schema_migrations WHERE version=3")).first()
        if not profiles_applied:
            InstructorProfile.__table__.create(conn, checkfirst=True)
            conn.execute(text("INSERT INTO schema_migrations(version) VALUES (3)"))
        materials_applied = conn.execute(text("SELECT version FROM schema_migrations WHERE version=4")).first()
        if not materials_applied:
            # Previous deployments retained extracted text only. Preserve all existing rows.
            if "pdf_data" not in {column["name"] for column in inspect(conn).get_columns("materials")}:
                binary_type = "BYTEA" if conn.dialect.name == "postgresql" else "BLOB"
                conn.execute(text(f"ALTER TABLE materials ADD COLUMN pdf_data {binary_type}"))
            conn.execute(text("INSERT INTO schema_migrations(version) VALUES (4)"))


def get_db():
    with SessionLocal() as db:
        yield db


if __name__ == "__main__":
    migrate()
