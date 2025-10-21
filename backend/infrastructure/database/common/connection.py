# backend/infrastructure/database/common/connection.py

"""
Database connection management using SQLAlchemy.
Handles connection pooling and session management.
"""
from typing import Generator, Optional
from contextlib import contextmanager
import logging

from sqlalchemy import create_engine, event, pool, text  # Added text import
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.engine import Engine

from config.settings import settings

logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    Manages database connections and sessions.
    Implements connection pooling and proper resource cleanup.
    """
    
    def __init__(self, database_url: Optional[str] = None):
        """
        Initialize database manager.
        
        Args:
            database_url: Database connection URL. Uses settings default if not provided.
        """
        self.database_url = database_url or settings.database_url
        self.engine = None
        self.SessionLocal = None
        self._initialize_engine()
    
    def _initialize_engine(self):
        """Create SQLAlchemy engine with connection pooling."""
        # Connection pool configuration for production use
        self.engine = create_engine(
            self.database_url,
            poolclass=pool.QueuePool,
            pool_size=20,  # Number of persistent connections
            max_overflow=40,  # Maximum overflow connections
            pool_timeout=30,  # Timeout for getting connection from pool
            pool_recycle=1800,  # Recycle connections after 30 minutes
            echo=settings.environment == "development",  # Log SQL in development
        )
        
        # Create session factory
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )
        
        # Register event listeners
        self._register_listeners()
        
        logger.info("Database engine initialized successfully")
    
    def _register_listeners(self):
        """Register SQLAlchemy event listeners for monitoring."""
        @event.listens_for(self.engine, "connect")
        def receive_connect(dbapi_conn, connection_record):
            """Set session parameters when connection is established."""
            with dbapi_conn.cursor() as cursor:
                cursor.execute("SET timezone='UTC'")
        
        @event.listens_for(self.engine, "checkout")
        def receive_checkout(dbapi_conn, connection_record, connection_proxy):
            """Validate connection on checkout from pool."""
            # Ping connection to verify it's still valid
            try:
                dbapi_conn.cursor().execute("SELECT 1")
            except Exception:
                # Connection is broken, raise DisconnectionError to remove from pool
                raise pool.exc.DisconnectionError()
    
    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """
        Provide a transactional scope for database operations.
        
        Yields:
            Session: SQLAlchemy session
        
        Example:
            with db_manager.get_session() as session:
                user = session.query(User).first()
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def get_db(self) -> Generator[Session, None, None]:
        """
        Dependency for FastAPI to get database session.
        
        Yields:
            Session: SQLAlchemy session
        """
        session = self.SessionLocal()
        try:
            yield session
        finally:
            session.close()
    
    def create_tables(self):
        """Create all database tables."""
        from infrastructure.database.models import Base
        Base.metadata.create_all(bind=self.engine)
        logger.info("Database tables created")
    
    def drop_tables(self):
        """Drop all database tables. Use with caution!"""
        from infrastructure.database.models import Base
        Base.metadata.drop_all(bind=self.engine)
        logger.warning("All database tables dropped")
    
    def check_connection(self) -> bool:
        """
        Check if database connection is working.
        
        Returns:
            bool: True if connection is successful
        """
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))  # Fixed: wrapped in text()
            return True
        except Exception as e:
            logger.error(f"Database connection check failed: {e}")
            return False
    
    def close(self):
        """Close database connections."""
        if self.engine:
            self.engine.dispose()
            logger.info("Database connections closed")


# Global database manager instance
db_manager = DatabaseManager()

# FastAPI dependency
def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency to get database session.
    
    Usage:
        @router.get("/items")
        def get_items(db: Session = Depends(get_db)):
            return db.query(Item).all()
    """
    session = db_manager.SessionLocal()
    try:
        yield session
    finally:
        session.close()