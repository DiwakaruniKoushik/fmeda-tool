# backend/domain/services/project_config_service.py

"""
Project Configuration Service

Handles loading and saving standard-specific project configuration.
Abstracts away which reliability standard is being used.
"""

from typing import Dict, Any, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from motor.motor_asyncio import AsyncIOMotorDatabase
import logging

from infrastructure.database.models import Project
from infrastructure.database.mil217f.schemas import CollectionNames

logger = logging.getLogger(__name__)


class ProjectConfigService:
    """
    Service to load/save standard-specific project configuration.
    
    Usage:
        service = ProjectConfigService(pg_session, mongo_db)
        
        # Load config (automatically detects which standard)
        config = await service.get_project_config(project_id)
        
        # Returns different structure based on standard:
        # MIL-217F: {"standard": "MIL_HDBK_217F", "config": {"environment": "GB", ...}}
        # IEC 62380: {"standard": "IEC_62380", "config": {"mission_profile": {...}, ...}}
    """
    
    def __init__(self, pg_session: Session, mongo_db: AsyncIOMotorDatabase):
        """
        Initialize service.
        
        Args:
            pg_session: PostgreSQL session
            mongo_db: MongoDB database
        """
        self.pg = pg_session
        self.mongo = mongo_db
    
    async def get_project_config(self, project_id: UUID) -> Optional[Dict[str, Any]]:
        """
        Get standard-specific configuration for a project.
        
        Automatically detects which standard the project uses and
        loads appropriate configuration from MongoDB.
        
        Args:
            project_id: Project UUID
        
        Returns:
            Dict with standard and config, or None if not configured
        
        Example:
            {
                "standard": "MIL_HDBK_217F",
                "config": {
                    "environment": "GB",
                    "default_quality": "Lower",
                    "ambient_temp": 25.0
                }
            }
            
        Note: project_id is NOT included in the config dict to avoid duplication.
        """
        # Get project to determine standard
        project = self.pg.query(Project).filter(Project.id == project_id).first()
        
        if not project:
            logger.warning(f"Project {project_id} not found")
            return None
        
        # Load config based on standard
        if project.reliability_standard == "MIL_HDBK_217F":
            config = await self._get_mil217f_config(project_id)
            if config:
                return {
                    "standard": "MIL_HDBK_217F",
                    "config": config
                }
        
        elif project.reliability_standard == "IEC_62380":
            config = await self._get_iec62380_config(project_id)
            if config:
                return {
                    "standard": "IEC_62380",
                    "config": config
                }
        
        else:
            logger.warning(f"Unknown reliability standard: {project.reliability_standard}")
        
        return None
    
    async def create_project_config(
        self, 
        project_id: UUID, 
        config_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Create standard-specific configuration for a project.
        
        Automatically routes to correct MongoDB collection based on project's standard.
        
        Args:
            project_id: Project UUID
            config_data: Standard-specific configuration
        
        Returns:
            Created config (without project_id to avoid duplication)
        """
        project = self.pg.query(Project).filter(Project.id == project_id).first()
        
        if not project:
            raise ValueError(f"Project {project_id} not found")
        
        if project.reliability_standard == "MIL_HDBK_217F":
            return await self._create_mil217f_config(project_id, config_data)
        
        elif project.reliability_standard == "IEC_62380":
            return await self._create_iec62380_config(project_id, config_data)
        
        else:
            raise ValueError(f"Unsupported reliability standard: {project.reliability_standard}")
    
    async def update_project_config(
        self,
        project_id: UUID,
        config_updates: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Update standard-specific configuration.
        
        Args:
            project_id: Project UUID
            config_updates: Fields to update
        
        Returns:
            Updated config (without project_id)
        """
        project = self.pg.query(Project).filter(Project.id == project_id).first()
        
        if not project:
            raise ValueError(f"Project {project_id} not found")
        
        if project.reliability_standard == "MIL_HDBK_217F":
            return await self._update_mil217f_config(project_id, config_updates)
        
        elif project.reliability_standard == "IEC_62380":
            return await self._update_iec62380_config(project_id, config_updates)
        
        else:
            raise ValueError(f"Unsupported reliability standard: {project.reliability_standard}")
    
    # ========================================================================
    # MIL-HDBK-217F Specific Methods
    # ========================================================================
    
    async def _get_mil217f_config(self, project_id: UUID) -> Optional[Dict[str, Any]]:
        """
        Get MIL-217F configuration from MongoDB.
        
        Returns config WITHOUT project_id to avoid duplication in API responses.
        """
        config = await self.mongo[CollectionNames.PROJECT_CONFIG].find_one({
            'project_id': str(project_id)
        })
        
        if config:
            # Remove MongoDB _id and project_id
            config.pop('_id', None)
            config.pop('project_id', None)  # Remove to avoid duplication!
        
        return config
    
    async def _create_mil217f_config(
        self, 
        project_id: UUID, 
        config_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Create MIL-217F configuration in MongoDB.
        
        Returns config WITHOUT project_id to avoid duplication in API responses.
        """
        config = {
            'project_id': str(project_id),  # Store in MongoDB for queries
            'environment': config_data.get('environment', 'GB'),
            'default_quality': config_data.get('default_quality', 'Lower'),
            'ambient_temp': config_data.get('ambient_temp', 25.0),
        }
        
        await self.mongo[CollectionNames.PROJECT_CONFIG].insert_one(config)
        
        # Return WITHOUT _id and project_id
        config.pop('_id', None)
        config.pop('project_id', None)  # Remove to avoid duplication!
        
        return config
    
    async def _update_mil217f_config(
        self,
        project_id: UUID,
        config_updates: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Update MIL-217F configuration in MongoDB.
        
        Returns config WITHOUT project_id to avoid duplication in API responses.
        """
        await self.mongo[CollectionNames.PROJECT_CONFIG].update_one(
            {'project_id': str(project_id)},
            {'$set': config_updates}
        )
        
        # Return updated config (without project_id)
        return await self._get_mil217f_config(project_id)
    
    # ========================================================================
    # IEC 62380 Specific Methods (Future)
    # ========================================================================
    
    async def _get_iec62380_config(self, project_id: UUID) -> Optional[Dict[str, Any]]:
        """Get IEC 62380 configuration from MongoDB (future implementation)"""
        # Collection: iec62380_project_config
        # Fields: mission_profile, thermal_cycling, etc.
        logger.info("IEC 62380 config not yet implemented")
        return None
    
    async def _create_iec62380_config(
        self,
        project_id: UUID,
        config_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create IEC 62380 configuration (future implementation)"""
        raise NotImplementedError("IEC 62380 not yet supported")
    
    async def _update_iec62380_config(
        self,
        project_id: UUID,
        config_updates: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Update IEC 62380 configuration (future implementation)"""
        raise NotImplementedError("IEC 62380 not yet supported")