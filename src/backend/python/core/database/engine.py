"""Database engine and session management."""

import logging
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from ..config import config

logger = logging.getLogger(__name__)


def get_engine():
    """Create and return SQLAlchemy engine."""
    database_url = config.database_url

    # SQLite specific settings
    if database_url.startswith("sqlite"):
        # Ensure data directory exists
        db_path = database_url.replace("sqlite:///", "")
        import os

        os.makedirs(os.path.dirname(db_path), exist_ok=True)

        engine = create_engine(
            database_url, connect_args={"check_same_thread": False}, poolclass=StaticPool, echo=config.is_development
        )
    else:
        # PostgreSQL or other databases
        engine = create_engine(
            database_url,
            pool_size=config.database_pool_size,
            max_overflow=config.get("DATABASE_MAX_OVERFLOW", 20),
            echo=config.is_development,
        )

    logger.info(f"Database engine created: {database_url}")
    return engine


# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False)


def get_session() -> Generator[Session, None, None]:
    """Get database session."""
    engine = get_engine()
    SessionLocal.configure(bind=engine)

    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()