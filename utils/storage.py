"""
File storage utilities for PDF generation service
"""

import os
import shutil
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

from utils.logger import setup_logger

logger = setup_logger(__name__)


class FileStorageService:
    """Service for handling file storage operations"""
    
    def __init__(self):
        self.base_dir = Path(__file__).parent.parent
        self.output_dir = self.base_dir / "output"
        self.temp_dir = self.base_dir / "temp"
        
        # Ensure directories exist
        self.output_dir.mkdir(exist_ok=True)
        self.temp_dir.mkdir(exist_ok=True)
        
        # Configuration
        self.max_file_age_days = int(os.getenv('MAX_FILE_AGE_DAYS', '7'))
        self.max_storage_size_mb = int(os.getenv('MAX_STORAGE_SIZE_MB', '1000'))
    
    def store_pdf(self, pdf_content: bytes, job_id: str, filename: str) -> Dict[str, Any]:
        """
        Store PDF file and return file information
        
        Args:
            pdf_content: PDF file content as bytes
            job_id: Job ID for organization
            filename: Desired filename
            
        Returns:
            Dict with file information (path, url, size, etc.)
        """
        
        try:
            # Create job-specific directory
            job_dir = self.output_dir / job_id
            job_dir.mkdir(exist_ok=True)
            
            # Generate file path
            file_path = job_dir / filename
            
            # Write PDF content
            with open(file_path, 'wb') as f:
                f.write(pdf_content)
            
            # Get file stats
            file_stats = file_path.stat()
            
            # Generate URL (this would be configurable based on your serving setup)
            base_url = os.getenv('FILE_BASE_URL', 'http://localhost:5000/files')
            file_url = f"{base_url}/{job_id}/{filename}"
            
            logger.info(f"PDF stored successfully: {file_path}")
            
            return {
                'path': str(file_path),
                'url': file_url,
                'size': file_stats.st_size,
                'created_at': datetime.fromtimestamp(file_stats.st_ctime).isoformat(),
                'job_id': job_id,
                'filename': filename
            }
            
        except Exception as e:
            logger.error(f"Error storing PDF for job {job_id}: {str(e)}")
            raise
    
    def get_file_info(self, job_id: str, filename: str) -> Optional[Dict[str, Any]]:
        """Get information about a stored file"""
        
        try:
            file_path = self.output_dir / job_id / filename
            
            if not file_path.exists():
                return None
            
            file_stats = file_path.stat()
            base_url = os.getenv('FILE_BASE_URL', 'http://localhost:5000/files')
            
            return {
                'path': str(file_path),
                'url': f"{base_url}/{job_id}/{filename}",
                'size': file_stats.st_size,
                'created_at': datetime.fromtimestamp(file_stats.st_ctime).isoformat(),
                'modified_at': datetime.fromtimestamp(file_stats.st_mtime).isoformat(),
                'job_id': job_id,
                'filename': filename
            }
            
        except Exception as e:
            logger.error(f"Error getting file info for {job_id}/{filename}: {str(e)}")
            return None
    
    def cleanup_file(self, file_path: str) -> bool:
        """Remove a specific file"""
        
        try:
            path = Path(file_path)
            if path.exists():
                path.unlink()
                logger.info(f"File cleaned up: {file_path}")
                
                # Remove empty parent directory if it's a job directory
                parent = path.parent
                if parent.parent == self.output_dir and not any(parent.iterdir()):
                    parent.rmdir()
                    logger.info(f"Empty job directory removed: {parent}")
                
                return True
            return False
            
        except Exception as e:
            logger.error(f"Error cleaning up file {file_path}: {str(e)}")
            return False
    
    def cleanup_old_files(self) -> Dict[str, Any]:
        """Clean up old files based on age"""
        
        logger.info("Starting cleanup of old files")
        
        cleanup_stats = {
            'files_removed': 0,
            'directories_removed': 0,
            'space_freed_mb': 0,
            'errors': []
        }
        
        try:
            cutoff_date = datetime.now() - timedelta(days=self.max_file_age_days)
            
            for job_dir in self.output_dir.iterdir():
                if not job_dir.is_dir():
                    continue
                
                try:
                    # Check all files in job directory
                    files_to_remove = []
                    for file_path in job_dir.rglob('*'):
                        if file_path.is_file():
                            file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                            if file_time < cutoff_date:
                                files_to_remove.append(file_path)
                    
                    # Remove old files
                    for file_path in files_to_remove:
                        try:
                            file_size = file_path.stat().st_size
                            file_path.unlink()
                            cleanup_stats['files_removed'] += 1
                            cleanup_stats['space_freed_mb'] += file_size / (1024 * 1024)
                            logger.debug(f"Removed old file: {file_path}")
                        except Exception as e:
                            cleanup_stats['errors'].append(f"Error removing {file_path}: {str(e)}")
                    
                    # Remove empty job directory
                    if not any(job_dir.iterdir()):
                        job_dir.rmdir()
                        cleanup_stats['directories_removed'] += 1
                        logger.debug(f"Removed empty directory: {job_dir}")
                
                except Exception as e:
                    cleanup_stats['errors'].append(f"Error processing directory {job_dir}: {str(e)}")
            
            # Also cleanup temp directory
            self._cleanup_temp_files(cleanup_stats)
            
            logger.info(f"Cleanup completed: {cleanup_stats}")
            return cleanup_stats
            
        except Exception as e:
            logger.error(f"Error during cleanup: {str(e)}")
            cleanup_stats['errors'].append(str(e))
            return cleanup_stats
    
    def _cleanup_temp_files(self, cleanup_stats: Dict[str, Any]):
        """Clean up temporary files"""
        
        try:
            # Remove temp files older than 1 hour
            cutoff_time = datetime.now() - timedelta(hours=1)
            
            for temp_file in self.temp_dir.rglob('*'):
                if temp_file.is_file():
                    file_time = datetime.fromtimestamp(temp_file.stat().st_mtime)
                    if file_time < cutoff_time:
                        try:
                            file_size = temp_file.stat().st_size
                            temp_file.unlink()
                            cleanup_stats['files_removed'] += 1
                            cleanup_stats['space_freed_mb'] += file_size / (1024 * 1024)
                        except Exception as e:
                            cleanup_stats['errors'].append(f"Error removing temp file {temp_file}: {str(e)}")
        
        except Exception as e:
            cleanup_stats['errors'].append(f"Error cleaning temp files: {str(e)}")
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """Get storage usage statistics"""
        
        try:
            stats = {
                'total_files': 0,
                'total_size_mb': 0,
                'job_directories': 0,
                'oldest_file': None,
                'newest_file': None
            }
            
            oldest_time = None
            newest_time = None
            
            for item in self.output_dir.rglob('*'):
                if item.is_file():
                    file_stats = item.stat()
                    stats['total_files'] += 1
                    stats['total_size_mb'] += file_stats.st_size / (1024 * 1024)
                    
                    file_time = datetime.fromtimestamp(file_stats.st_mtime)
                    if oldest_time is None or file_time < oldest_time:
                        oldest_time = file_time
                        stats['oldest_file'] = str(item)
                    
                    if newest_time is None or file_time > newest_time:
                        newest_time = file_time
                        stats['newest_file'] = str(item)
                
                elif item.is_dir() and item.parent == self.output_dir:
                    stats['job_directories'] += 1
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting storage stats: {str(e)}")
            return {'error': str(e)}
