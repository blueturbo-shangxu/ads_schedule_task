"""Database connection and session management"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.declarative import declarative_base
from contextlib import contextmanager
from typing import Generator
from ..utils.config import config
from ..utils.logger import logger

# Base class for models
Base = declarative_base()


class Database:
    """Database manager"""

    def __init__(self):
        """Initialize database connection"""
        self.engine = None
        self.SessionLocal = None
        self._connect()

    def _connect(self):
        """Create database connection"""
        db_config = config.database

        # Build connection URL
        database_url = (
            f"postgresql://{db_config['username']}:{db_config['password']}"
            f"@{db_config['host']}:{db_config['port']}/{db_config['database']}"
        )

        # Create engine
        self.engine = create_engine(
            database_url,
            pool_size=db_config.get('pool_size', 10),
            max_overflow=db_config.get('max_overflow', 20),
            echo=db_config.get('echo', False),
            pool_pre_ping=True,  # Verify connection before using
            pool_recycle=3600,  # Recycle connections every hour
        )

        # Create session factory
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )

        logger.info(f"Database connected: {db_config['host']}:{db_config['port']}/{db_config['database']}")

    def get_session(self) -> Session:
        """
        Get database session

        Returns:
            Database session
        """
        return self.SessionLocal()

    @contextmanager
    def session_scope(self) -> Generator[Session, None, None]:
        """
        Provide a transactional scope for database operations

        Yields:
            Database session

        Example:
            with db.session_scope() as session:
                session.query(Model).all()
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()

    def create_all_tables(self):
        """Create all tables (for testing only)"""
        Base.metadata.create_all(bind=self.engine)
        logger.info("All tables created")

    def drop_all_tables(self):
        """Drop all tables (for testing only)"""
        Base.metadata.drop_all(bind=self.engine)
        logger.warning("All tables dropped")


# Global database instance
db = Database()


def get_db() -> Generator[Session, None, None]:
    """
    Dependency for FastAPI to get database session

    Yields:
        Database session
    """
    session = db.get_session()
    try:
        yield session
    finally:
        session.close()
