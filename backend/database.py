from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from config import settings


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_DIR = PROJECT_ROOT / "database"

DATABASE_DIR.mkdir(parents=True, exist_ok=True)


# Database configuration
if settings.DATABASE_URL.startswith("sqlite:///"):

    database_file = settings.DATABASE_URL.replace(
        "sqlite:///",
        "",
        1
    )

    if database_file == "college.db":
        database_file = DATABASE_DIR / "college.db"
    else:
        database_file = Path(database_file)

    database_file.parent.mkdir(parents=True, exist_ok=True)

    DATABASE_URL = f"sqlite:///{database_file}"

else:
    DATABASE_URL = settings.DATABASE_URL


# SQLAlchemy engine
engine = create_engine(
    DATABASE_URL,
    connect_args=(
        {"check_same_thread": False}
        if DATABASE_URL.startswith("sqlite")
        else {}
    ),
    pool_pre_ping=True
)


# Database session
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


# Declarative model base
class Base(DeclarativeBase):
    pass


# Database dependency
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()