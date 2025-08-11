"""
Cross-platform path utilities for the orchestration system.
Provides clean, secure, and portable path handling across different operating systems.
"""

import os
import sys
from pathlib import Path
from typing import Union, Optional, List
from urllib.parse import urlparse

class PathUtils:
    """
    Utility class for cross-platform path operations with security considerations.
    """
    
    @staticmethod
    def normalize_path(path: Union[str, Path]) -> Path:
        """
        Normalize a path for cross-platform compatibility.
        
        Args:
            path: Path to normalize
            
        Returns:
            Normalized Path object
        """
        if isinstance(path, str):
            path = Path(path)
        
        # Resolve any relative components and normalize
        return path.expanduser().resolve()
    
    @staticmethod
    def is_safe_path(path: Union[str, Path], base_path: Optional[Union[str, Path]] = None) -> bool:
        """
        Check if a path is safe (no directory traversal attacks).
        
        Args:
            path: Path to check
            base_path: Base path to restrict access to (defaults to current directory)
            
        Returns:
            True if path is safe, False otherwise
        """
        try:
            normalized_path = PathUtils.normalize_path(path)
            
            if base_path is None:
                base_path = Path.cwd()
            else:
                base_path = PathUtils.normalize_path(base_path)
            
            # Check if the normalized path is within the base path
            try:
                normalized_path.relative_to(base_path)
                return True
            except ValueError:
                # Path is outside base_path
                return False
                
        except Exception:
            return False
    
    @staticmethod
    def create_directory_safe(path: Union[str, Path], mode: int = 0o755) -> bool:
        """
        Safely create a directory with proper permissions.
        
        Args:
            path: Directory path to create
            mode: Directory permissions (Unix systems only)
            
        Returns:
            True if directory was created or already exists, False otherwise
        """
        try:
            normalized_path = PathUtils.normalize_path(path)
            
            # Check if path is safe
            if not PathUtils.is_safe_path(normalized_path):
                return False
            
            # Create directory
            normalized_path.mkdir(parents=True, exist_ok=True, mode=mode)
            return True
            
        except Exception:
            return False
    
    @staticmethod
    def get_relative_path(path: Union[str, Path], base: Union[str, Path]) -> Optional[Path]:
        """
        Get relative path from base to target path.
        
        Args:
            path: Target path
            base: Base path
            
        Returns:
            Relative path or None if not possible
        """
        try:
            normalized_path = PathUtils.normalize_path(path)
            normalized_base = PathUtils.normalize_path(base)
            
            return normalized_path.relative_to(normalized_base)
            
        except ValueError:
            return None
    
    @staticmethod
    def join_path_safe(*parts: Union[str, Path]) -> Optional[Path]:
        """
        Safely join path components.
        
        Args:
            *parts: Path components to join
            
        Returns:
            Joined path or None if unsafe
        """
        try:
            # Convert all parts to strings and join
            path_parts = []
            for part in parts:
                if isinstance(part, Path):
                    path_parts.append(str(part))
                else:
                    path_parts.append(str(part))
            
            # Join using pathlib
            result_path = Path(*path_parts)
            
            # Check for directory traversal attempts
            path_str = str(result_path)
            if '..' in path_str or path_str.startswith('/'):
                # Only allow relative paths without traversal
                return None
            
            return result_path
            
        except Exception:
            return None
    
    @staticmethod
    def get_file_size(path: Union[str, Path]) -> Optional[int]:
        """
        Get file size safely.
        
        Args:
            path: File path
            
        Returns:
            File size in bytes or None if error
        """
        try:
            normalized_path = PathUtils.normalize_path(path)
            
            if not PathUtils.is_safe_path(normalized_path):
                return None
            
            if normalized_path.is_file():
                return normalized_path.stat().st_size
            
            return None
            
        except Exception:
            return None
    
    @staticmethod
    def list_directory_safe(path: Union[str, Path], pattern: str = "*") -> List[Path]:
        """
        Safely list directory contents.
        
        Args:
            path: Directory path
            pattern: Glob pattern to match
            
        Returns:
            List of paths matching pattern
        """
        try:
            normalized_path = PathUtils.normalize_path(path)
            
            if not PathUtils.is_safe_path(normalized_path):
                return []
            
            if not normalized_path.is_dir():
                return []
            
            return list(normalized_path.glob(pattern))
            
        except Exception:
            return []
    
    @staticmethod
    def get_temp_directory() -> Path:
        """
        Get system temporary directory.
        
        Returns:
            Path to temporary directory
        """
        import tempfile
        return Path(tempfile.gettempdir())
    
    @staticmethod
    def get_home_directory() -> Path:
        """
        Get user home directory.
        
        Returns:
            Path to home directory
        """
        return Path.home()
    
    @staticmethod
    def get_current_directory() -> Path:
        """
        Get current working directory.
        
        Returns:
            Path to current directory
        """
        return Path.cwd()
    
    @staticmethod
    def is_absolute(path: Union[str, Path]) -> bool:
        """
        Check if path is absolute.
        
        Args:
            path: Path to check
            
        Returns:
            True if absolute, False otherwise
        """
        if isinstance(path, str):
            path = Path(path)
        return path.is_absolute()
    
    @staticmethod
    def get_file_extension(path: Union[str, Path]) -> str:
        """
        Get file extension.
        
        Args:
            path: File path
            
        Returns:
            File extension (including dot) or empty string
        """
        if isinstance(path, str):
            path = Path(path)
        return path.suffix
    
    @staticmethod
    def get_filename_without_extension(path: Union[str, Path]) -> str:
        """
        Get filename without extension.
        
        Args:
            path: File path
            
        Returns:
            Filename without extension
        """
        if isinstance(path, str):
            path = Path(path)
        return path.stem
    
    @staticmethod
    def get_parent_directory(path: Union[str, Path]) -> Path:
        """
        Get parent directory of path.
        
        Args:
            path: Path to get parent of
            
        Returns:
            Parent directory path
        """
        if isinstance(path, str):
            path = Path(path)
        return path.parent
    
    @staticmethod
    def path_exists(path: Union[str, Path]) -> bool:
        """
        Check if path exists safely.
        
        Args:
            path: Path to check
            
        Returns:
            True if exists and is safe, False otherwise
        """
        try:
            normalized_path = PathUtils.normalize_path(path)
            
            if not PathUtils.is_safe_path(normalized_path):
                return False
            
            return normalized_path.exists()
            
        except Exception:
            return False
    
    @staticmethod
    def remove_file_safe(path: Union[str, Path]) -> bool:
        """
        Safely remove a file.
        
        Args:
            path: File path to remove
            
        Returns:
            True if removed successfully, False otherwise
        """
        try:
            normalized_path = PathUtils.normalize_path(path)
            
            if not PathUtils.is_safe_path(normalized_path):
                return False
            
            if normalized_path.is_file():
                normalized_path.unlink()
                return True
            
            return False
            
        except Exception:
            return False
    
    @staticmethod
    def copy_file_safe(source: Union[str, Path], destination: Union[str, Path]) -> bool:
        """
        Safely copy a file.
        
        Args:
            source: Source file path
            destination: Destination file path
            
        Returns:
            True if copied successfully, False otherwise
        """
        try:
            import shutil
            
            normalized_source = PathUtils.normalize_path(source)
            normalized_dest = PathUtils.normalize_path(destination)
            
            if not PathUtils.is_safe_path(normalized_source):
                return False
            
            if not PathUtils.is_safe_path(normalized_dest):
                return False
            
            if not normalized_source.is_file():
                return False
            
            # Create destination directory if needed
            normalized_dest.parent.mkdir(parents=True, exist_ok=True)
            
            shutil.copy2(normalized_source, normalized_dest)
            return True
            
        except Exception:
            return False
    
    @staticmethod
    def get_disk_usage(path: Union[str, Path]) -> Optional[dict]:
        """
        Get disk usage for path.
        
        Args:
            path: Path to check
            
        Returns:
            Dictionary with total, used, and free space in bytes
        """
        try:
            normalized_path = PathUtils.normalize_path(path)
            
            if not PathUtils.is_safe_path(normalized_path):
                return None
            
            if not normalized_path.exists():
                return None
            
            usage = os.statvfs(normalized_path) if hasattr(os, 'statvfs') else None
            if usage:
                return {
                    'total': usage.f_frsize * usage.f_blocks,
                    'free': usage.f_frsize * usage.f_bavail,
                    'used': usage.f_frsize * (usage.f_blocks - usage.f_bavail)
                }
            
            # Fallback for Windows
            if sys.platform == 'win32':
                import shutil
                total, used, free = shutil.disk_usage(normalized_path)
                return {
                    'total': total,
                    'free': free,
                    'used': used
                }
            
            return None
            
        except Exception:
            return None
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """
        Sanitize filename for cross-platform compatibility.
        
        Args:
            filename: Original filename
            
        Returns:
            Sanitized filename
        """
        # Remove or replace invalid characters
        invalid_chars = '<>:"/\\|?*'
        sanitized = filename
        
        for char in invalid_chars:
            sanitized = sanitized.replace(char, '_')
        
        # Remove leading/trailing whitespace and dots
        sanitized = sanitized.strip('. ')
        
        # Ensure filename is not empty
        if not sanitized:
            sanitized = 'unnamed_file'
        
        # Limit length
        if len(sanitized) > 255:
            name, ext = os.path.splitext(sanitized)
            max_name_len = 255 - len(ext)
            sanitized = name[:max_name_len] + ext
        
        return sanitized
