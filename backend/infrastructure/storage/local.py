# backend/infrastructure/storage/local.py

import os
import shutil
from pathlib import Path
from typing import Optional, BinaryIO
from uuid import uuid4
import hashlib
import json
import logging
from datetime import datetime

from config.settings import settings

logger = logging.getLogger(__name__)


class LocalFileStorage:
    """
    Local file storage implementation for development and single-server deployments.
    Stores uploaded netlists and generated results.
    """
    
    def __init__(self, base_path: Optional[str] = None):
        """
        Initialize local storage with base path
        
        Args:
            base_path: Base directory for file storage. Uses settings if not provided.
        """
        self.base_path = Path(base_path or settings.upload_dir)
        self.results_path = Path(settings.results_dir)
        
        # Create directories if they don't exist
        self.base_path.mkdir(parents=True, exist_ok=True)
        self.results_path.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        self.netlists_dir = self.base_path / "netlists"
        self.temp_dir = self.base_path / "temp"
        self.exports_dir = self.results_path / "exports"
        
        for dir in [self.netlists_dir, self.temp_dir, self.exports_dir]:
            dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Initialized local storage at {self.base_path}")
    
    async def save_netlist(
        self,
        project_id: str,
        file_content: bytes,
        filename: str,
        metadata: Optional[dict] = None
    ) -> dict:
        """
        Save an uploaded netlist file
        
        Args:
            project_id: Project UUID
            file_content: File content as bytes
            filename: Original filename
            metadata: Optional metadata to store with the file
            
        Returns:
            Dictionary with file information including storage path and hash
        """
        # Create project directory
        project_dir = self.netlists_dir / str(project_id)
        project_dir.mkdir(exist_ok=True)
        
        # Generate unique filename to avoid collisions
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        file_extension = Path(filename).suffix
        safe_filename = f"{timestamp}_{uuid4().hex[:8]}{file_extension}"
        file_path = project_dir / safe_filename
        
        # Calculate file hash for integrity
        file_hash = hashlib.sha256(file_content).hexdigest()
        
        # Save the file
        try:
            with open(file_path, 'wb') as f:
                f.write(file_content)
            
            # Save metadata if provided
            if metadata:
                metadata_path = file_path.with_suffix('.meta.json')
                metadata_dict = {
                    "original_filename": filename,
                    "upload_timestamp": timestamp,
                    "file_hash": file_hash,
                    "file_size": len(file_content),
                    **metadata
                }
                with open(metadata_path, 'w') as f:
                    json.dump(metadata_dict, f, indent=2)
            
            logger.info(f"Saved netlist for project {project_id}: {safe_filename}")
            
            return {
                "storage_path": str(file_path.relative_to(self.base_path)),
                "original_filename": filename,
                "saved_filename": safe_filename,
                "file_hash": file_hash,
                "file_size": len(file_content),
                "timestamp": timestamp
            }
            
        except Exception as e:
            logger.error(f"Error saving netlist: {str(e)}")
            # Clean up on error
            if file_path.exists():
                file_path.unlink()
            raise
    
    async def get_netlist(self, project_id: str, filename: str) -> bytes:
        """
        Retrieve a saved netlist file
        
        Args:
            project_id: Project UUID
            filename: Saved filename (not original)
            
        Returns:
            File content as bytes
        """
        file_path = self.netlists_dir / str(project_id) / filename
        
        if not file_path.exists():
            raise FileNotFoundError(f"Netlist not found: {filename}")
        
        with open(file_path, 'rb') as f:
            return f.read()
    
    async def delete_netlist(self, project_id: str, filename: str) -> bool:
        """
        Delete a netlist file
        
        Args:
            project_id: Project UUID
            filename: Saved filename
            
        Returns:
            True if deleted, False if not found
        """
        file_path = self.netlists_dir / str(project_id) / filename
        metadata_path = file_path.with_suffix('.meta.json')
        
        if file_path.exists():
            file_path.unlink()
            if metadata_path.exists():
                metadata_path.unlink()
            logger.info(f"Deleted netlist: {filename}")
            return True
        
        return False
    
    async def list_netlists(self, project_id: str) -> list:
        """
        List all netlists for a project
        
        Args:
            project_id: Project UUID
            
        Returns:
            List of netlist information dictionaries
        """
        project_dir = self.netlists_dir / str(project_id)
        
        if not project_dir.exists():
            return []
        
        netlists = []
        for file_path in project_dir.glob("*.net"):
            metadata_path = file_path.with_suffix('.meta.json')
            
            file_info = {
                "filename": file_path.name,
                "file_size": file_path.stat().st_size,
                "modified_time": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat()
            }
            
            # Load metadata if exists
            if metadata_path.exists():
                with open(metadata_path, 'r') as f:
                    metadata = json.load(f)
                    file_info.update(metadata)
            
            netlists.append(file_info)
        
        return netlists
    
    async def save_export(
        self,
        project_id: str,
        export_content: bytes,
        export_type: str = "excel",
        metadata: Optional[dict] = None
    ) -> dict:
        """
        Save an exported FMEDA result file
        
        Args:
            project_id: Project UUID
            export_content: Export file content
            export_type: Type of export (excel, csv, etc.)
            metadata: Optional metadata
            
        Returns:
            Dictionary with export file information
        """
        # Create project export directory
        project_dir = self.exports_dir / str(project_id)
        project_dir.mkdir(exist_ok=True)
        
        # Generate filename
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        extension = ".xlsx" if export_type == "excel" else f".{export_type}"
        filename = f"fmeda_export_{timestamp}{extension}"
        file_path = project_dir / filename
        
        # Save the file
        try:
            with open(file_path, 'wb') as f:
                f.write(export_content)
            
            # Save metadata
            if metadata:
                metadata_path = file_path.with_suffix('.meta.json')
                metadata_dict = {
                    "export_timestamp": timestamp,
                    "export_type": export_type,
                    "file_size": len(export_content),
                    **metadata
                }
                with open(metadata_path, 'w') as f:
                    json.dump(metadata_dict, f, indent=2)
            
            logger.info(f"Saved export for project {project_id}: {filename}")
            
            return {
                "export_path": str(file_path.relative_to(self.results_path)),
                "filename": filename,
                "export_type": export_type,
                "file_size": len(export_content),
                "timestamp": timestamp,
                "download_url": f"/api/v1/projects/{project_id}/exports/{filename}"
            }
            
        except Exception as e:
            logger.error(f"Error saving export: {str(e)}")
            if file_path.exists():
                file_path.unlink()
            raise
    
    async def get_export(self, project_id: str, filename: str) -> bytes:
        """
        Retrieve an export file
        
        Args:
            project_id: Project UUID
            filename: Export filename
            
        Returns:
            File content as bytes
        """
        file_path = self.exports_dir / str(project_id) / filename
        
        if not file_path.exists():
            raise FileNotFoundError(f"Export not found: {filename}")
        
        with open(file_path, 'rb') as f:
            return f.read()
    
    async def clean_temp_files(self, older_than_hours: int = 24):
        """
        Clean up temporary files older than specified hours
        
        Args:
            older_than_hours: Delete files older than this many hours
        """
        from datetime import timedelta
        
        cutoff_time = datetime.utcnow() - timedelta(hours=older_than_hours)
        
        cleaned_count = 0
        for temp_file in self.temp_dir.glob("*"):
            if temp_file.is_file():
                file_time = datetime.fromtimestamp(temp_file.stat().st_mtime)
                if file_time < cutoff_time:
                    temp_file.unlink()
                    cleaned_count += 1
        
        if cleaned_count > 0:
            logger.info(f"Cleaned {cleaned_count} temporary files")
    
    async def delete_project_files(self, project_id: str):
        """
        Delete all files associated with a project
        
        Args:
            project_id: Project UUID to delete files for
        """
        # Delete netlists
        netlists_dir = self.netlists_dir / str(project_id)
        if netlists_dir.exists():
            shutil.rmtree(netlists_dir)
            logger.info(f"Deleted netlists for project {project_id}")
        
        # Delete exports
        exports_dir = self.exports_dir / str(project_id)
        if exports_dir.exists():
            shutil.rmtree(exports_dir)
            logger.info(f"Deleted exports for project {project_id}")
    
    def get_storage_stats(self) -> dict:
        """
        Get storage statistics
        
        Returns:
            Dictionary with storage usage information
        """
        def get_dir_size(path: Path) -> int:
            """Calculate total size of a directory"""
            total = 0
            for entry in path.glob("**/*"):
                if entry.is_file():
                    total += entry.stat().st_size
            return total
        
        netlists_size = get_dir_size(self.netlists_dir)
        exports_size = get_dir_size(self.exports_dir)
        temp_size = get_dir_size(self.temp_dir)
        
        return {
            "netlists": {
                "count": len(list(self.netlists_dir.glob("**/*.net"))),
                "size_bytes": netlists_size,
                "size_mb": round(netlists_size / (1024 * 1024), 2)
            },
            "exports": {
                "count": len(list(self.exports_dir.glob("**/*.xlsx"))),
                "size_bytes": exports_size,
                "size_mb": round(exports_size / (1024 * 1024), 2)
            },
            "temp": {
                "count": len(list(self.temp_dir.glob("*"))),
                "size_bytes": temp_size,
                "size_mb": round(temp_size / (1024 * 1024), 2)
            },
            "total": {
                "size_bytes": netlists_size + exports_size + temp_size,
                "size_mb": round((netlists_size + exports_size + temp_size) / (1024 * 1024), 2)
            }
        }


# Create a singleton instance for use in the application
storage = LocalFileStorage()