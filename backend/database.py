import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Default: SQLite file next to this package (no MySQL required for local dev).
# Production: set DATABASE_URL, e.g.
#   mysql+mysqlconnector://USER:PASS@localhost:3306/safehorizon
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_DEFAULT_SQLITE = "sqlite:///" + os.path.join(_BASE_DIR, "safehorizon.db").replace(
    "\\", "/"
)

DATABASE_URL = os.getenv("DATABASE_URL", _DEFAULT_SQLITE)


def _create_engine():
    if DATABASE_URL.startswith("sqlite"):
        return create_engine(
            DATABASE_URL,
            connect_args={"check_same_thread": False},
            pool_pre_ping=True,
        )
    return create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_size=20,
        max_overflow=40,
    )


engine = _create_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()
