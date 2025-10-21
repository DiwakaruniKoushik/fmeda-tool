# backend/infrastructure/database/common/mongo_connection.py

"""
MongoDB connection management using Motor (async MongoDB driver).
Handles connection pooling and database operations for MIL-HDBK-217F calculation data.
"""
from typing import Optional, Dict, Any
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
import logging

from config.settings import settings

logger = logging.getLogger(__name__)


class MongoDBManager:
    """
    Manages MongoDB connections for MIL-HDBK-217F calculation data.
    
    Uses Motor for async operations and PyMongo for sync operations.
    Implements connection pooling and proper resource cleanup.
    """
    
    def __init__(self, mongodb_url: Optional[str] = None):
        """
        Initialize MongoDB manager.
        
        Args:
            mongodb_url: MongoDB connection URL. Uses settings default if not provided.
        """
        self.mongodb_url = mongodb_url or settings.mongodb_url
        self.database_name = settings.mongodb_database
        
        # Async client (for FastAPI async endpoints)
        self.async_client: Optional[AsyncIOMotorClient] = None
        self.async_db: Optional[AsyncIOMotorDatabase] = None
        
        # Sync client (for background jobs and seeding)
        self.sync_client: Optional[MongoClient] = None
        self.sync_db = None
        
        self._initialize_clients()
    
    def _initialize_clients(self):
        """Initialize both async and sync MongoDB clients."""
        try:
            # Async client for API endpoints
            self.async_client = AsyncIOMotorClient(
                self.mongodb_url,
                maxPoolSize=50,  # Connection pool size
                minPoolSize=10,
                maxIdleTimeMS=45000,  # Close idle connections after 45s
                serverSelectionTimeoutMS=5000,  # 5s timeout
            )
            self.async_db = self.async_client[self.database_name]
            
            # Sync client for seeding and background jobs
            self.sync_client = MongoClient(
                self.mongodb_url,
                maxPoolSize=50,
                minPoolSize=10,
                maxIdleTimeMS=45000,
                serverSelectionTimeoutMS=5000,
            )
            self.sync_db = self.sync_client[self.database_name]
            
            logger.info(f"MongoDB clients initialized for database: {self.database_name}")
            
        except Exception as e:
            logger.error(f"Failed to initialize MongoDB clients: {e}")
            raise
    
    async def check_connection(self) -> bool:
        """
        Check if MongoDB connection is working (async).
        
        Returns:
            bool: True if connection is successful
        """
        try:
            await self.async_client.admin.command('ping')
            return True
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"MongoDB connection check failed: {e}")
            return False
    
    def check_connection_sync(self) -> bool:
        """
        Check if MongoDB connection is working (sync).
        
        Returns:
            bool: True if connection is successful
        """
        try:
            self.sync_client.admin.command('ping')
            return True
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"MongoDB connection check failed: {e}")
            return False
    
    def get_database(self) -> AsyncIOMotorDatabase:
        """
        Get async database instance for API endpoints.
        
        Returns:
            AsyncIOMotorDatabase: Async database instance
        """
        return self.async_db
    
    def get_sync_database(self):
        """
        Get sync database instance for seeding and background jobs.
        
        Returns:
            Database: Sync database instance
        """
        return self.sync_db
    
    async def create_indexes(self):
        """
        Create indexes for all collections (async).
        Should be called once during application startup.
        """
        logger.info("Creating MongoDB indexes...")
        
        # mil217f_styles collection indexes
        await self.async_db.mil217f_styles.create_index("style_code", unique=True)
        await self.async_db.mil217f_styles.create_index("component_type")
        
        # mil217f_component_calculations collection indexes
        await self.async_db.mil217f_component_calculations.create_index(
            "component_id", 
            unique=True
        )
        await self.async_db.mil217f_component_calculations.create_index("style_code")
        
        # mil217f_project_config collection indexes
        await self.async_db.mil217f_project_config.create_index(
            "project_id", 
            unique=True
        )
        
        logger.info("MongoDB indexes created successfully")
    
    def create_indexes_sync(self):
        """
        Create indexes for all collections (sync).
        Used during initial setup.
        """
        logger.info("Creating MongoDB indexes (sync)...")
        
        # mil217f_styles collection indexes
        self.sync_db.mil217f_styles.create_index("style_code", unique=True)
        self.sync_db.mil217f_styles.create_index("component_type")
        
        # mil217f_component_calculations collection indexes
        self.sync_db.mil217f_component_calculations.create_index(
            "component_id", 
            unique=True
        )
        self.sync_db.mil217f_component_calculations.create_index("style_code")
        
        # mil217f_project_config collection indexes
        self.sync_db.mil217f_project_config.create_index(
            "project_id", 
            unique=True
        )
        
        logger.info("MongoDB indexes created successfully (sync)")
    
    async def drop_database(self):
        """
        Drop the entire database. Use with extreme caution!
        Only in development mode.
        """
        if settings.environment != "development":
            raise RuntimeError("Cannot drop database in production!")
        
        await self.async_client.drop_database(self.database_name)
        logger.warning(f"Dropped MongoDB database: {self.database_name}")
    
    def drop_database_sync(self):
        """
        Drop the entire database (sync). Use with extreme caution!
        Only in development mode.
        """
        if settings.environment != "development":
            raise RuntimeError("Cannot drop database in production!")
        
        self.sync_client.drop_database(self.database_name)
        logger.warning(f"Dropped MongoDB database: {self.database_name}")
    
    def close(self):
        """Close MongoDB connections."""
        if self.async_client:
            self.async_client.close()
        if self.sync_client:
            self.sync_client.close()
        logger.info("MongoDB connections closed")


# Global MongoDB manager instance
mongo_manager = MongoDBManager()


# FastAPI dependency for async endpoints
async def get_mongo_db() -> AsyncIOMotorDatabase:
    """
    FastAPI dependency to get MongoDB database instance.
    
    Usage:
        @router.get("/styles")
        async def get_styles(mongo_db = Depends(get_mongo_db)):
            styles = await mongo_db.mil217f_styles.find().to_list(100)
            return styles
    """
    return mongo_manager.get_database()


# Sync access for seeding and background jobs
def get_mongo_db_sync():
    """
    Get sync MongoDB database instance for seeding.
    
    Usage:
        db = get_mongo_db_sync()
        db.mil217f_styles.insert_one({...})
    """
    return mongo_manager.get_sync_database()