#!/usr/bin/env python3
"""Initialize the database with tables and sample data."""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root / "src" / "python"))

from core.database import get_engine, Base
from core.logging import setup_logging, get_logger
from core.config import config

# Import models (we'll create these later)
# from models import User, Client, Video, etc.

logger = get_logger(__name__)


def init_database():
    """Initialize database with all tables."""
    setup_logging(log_level=config.log_level)
    
    logger.info("Initializing database...")
    
    # Create engine
    engine = get_engine()
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    logger.info("Database initialized successfully!")
    
    # TODO: Add sample data if needed
    
    return True


def drop_all_tables():
    """Drop all tables (use with caution!)."""
    logger.warning("Dropping all database tables...")
    
    engine = get_engine()
    Base.metadata.drop_all(bind=engine)
    
    logger.info("All tables dropped.")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Database initialization script")
    parser.add_argument("--drop", action="store_true", help="Drop all tables first")
    args = parser.parse_args()
    
    if args.drop:
        response = input("Are you sure you want to drop all tables? (yes/no): ")
        if response.lower() == "yes":
            drop_all_tables()
        else:
            print("Aborted.")
            sys.exit(0)
    
    init_database()