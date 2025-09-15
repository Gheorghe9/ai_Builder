"""
File operations for AI Mentor Pro.

Provides utilities for file and directory operations, including creating, reading,
updating, and deleting files, as well as monitoring file system changes.
"""

import asyncio
import hashlib
import logging
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, List, Optional, Set, Tuple, Union
from dataclasses import dataclass, field
from datetime import datetime

from watchdog.observers import Observer
from watchdog.events import (
    FileSystemEvent,
    FileSystemEventHandler,
    FileCreatedEvent,
    FileModifiedEvent,
    FileDeletedEvent,
    FileMovedEvent,
    FileSystemMovedEvent,
)

from ..utils import ensure_directory, get_file_checksum, is_subpath, run_async

logger = logging.getLogger(__name__)

# File type categories
TEXT_FILE_EXTS = {
    ".txt", ".md", ".markdown", ".rst", ".json", ".yaml", ".yml", ".toml",
    ".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css", ".scss", ".sass",
    ".java", ".c", ".cpp", ".h", ".hpp", ".cs", ".go", ".rs", ".rb", ".php",
    ".sh", ".bat", ".ps1", ".sql", ".graphql", ".gql", ".dockerfile", ".env"
}

CODE_FILE_EXTS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".c", ".cpp", ".h", ".hpp",
    ".cs", ".go", ".rs", ".rb", ".php", ".sh", ".bat", ".ps1", ".sql", ".graphql",
    ".gql"
}

CONFIG_FILE_EXTS = {
    ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".env", ".env.local",
    ".gitignore", ".dockerignore", ".editorconfig"
}

# Maximum file size to process (10MB)
MAX_FILE_SIZE = 10 * 1024 * 1024


@dataclass
class FileInfo:
    """Information about a file."""
    path: Path
    size: int
    modified: float
    checksum: str = ""
    content_type: str = ""
    encoding: str = "utf-8"
    is_binary: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_path(cls, path: Union[str, Path]) -> 'FileInfo':
        """Create a FileInfo instance from a file path."""
        path = Path(path).resolve()
        if not path.exists() or not path.is_file():
            raise FileNotFoundError(f"File not found: {path}")
        
        stat = path.stat()
        return cls(
            path=path,
            size=stat.st_size,
            modified=stat.st_mtime,
            checksum=get_file_checksum(path) if stat.st_size < MAX_FILE_SIZE else "",
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "path": str(self.path),
            "size": self.size,
            "modified": self.modified,
            "checksum": self.checksum,
            "content_type": self.content_type,
            "encoding": self.encoding,
            "is_binary": self.is_binary,
            "metadata": self.metadata,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'FileInfo':
        """Create a FileInfo instance from a dictionary."""
        return cls(
            path=Path(data["path"]),
            size=data["size"],
            modified=data["modified"],
            checksum=data.get("checksum", ""),
            content_type=data.get("content_type", ""),
            encoding=data.get("encoding", "utf-8"),
            is_binary=data.get("is_binary", False),
            metadata=data.get("metadata", {}),
        )


class FileManager:
    """Manages file operations for AI Mentor Pro."""
    
    def __init__(self, base_dir: Optional[Union[str, Path]] = None):
        """Initialize the file manager.
        
        Args:
            base_dir: Base directory for relative paths. Defaults to current working directory.
        """
        self.base_dir = Path(base_dir or Path.cwd()).resolve()
        self._temp_dir = None
    
    @property
    def temp_dir(self) -> Path:
        """Get a temporary directory that will be cleaned up on exit."""
        if self._temp_dir is None or not self._temp_dir.exists():
            self._temp_dir = Path(tempfile.mkdtemp(prefix="ai_mentor_"))
            # Register cleanup on exit
            import atexit
            atexit.register(self.cleanup_temp_dir)
        return self._temp_dir
    
    def cleanup_temp_dir(self):
        """Clean up the temporary directory."""
        if self._temp_dir and self._temp_dir.exists():
            try:
                shutil.rmtree(self._temp_dir, ignore_errors=True)
            except Exception as e:
                logger.warning(f"Failed to clean up temp directory: {e}")
    
    def resolve_path(self, path: Union[str, Path]) -> Path:
        """Resolve a path relative to the base directory."""
        path = Path(path)
        if not path.is_absolute():
            path = self.base_dir / path
        return path.resolve()
    
    def ensure_path_in_base(self, path: Union[str, Path]) -> Path:
        """Ensure a path is within the base directory."""
        path = self.resolve_path(path)
        if not is_subpath(self.base_dir, path):
            raise ValueError(f"Path {path} is outside base directory {self.base_dir}")
        return path
    
    def read_file(
        self, 
        path: Union[str, Path], 
        binary: bool = False,
        encoding: str = "utf-8",
        errors: str = "strict",
    ) -> Union[str, bytes]:
        """Read the contents of a file.
        
        Args:
            path: Path to the file.
            binary: Whether to read the file in binary mode.
            encoding: Text encoding to use (ignored in binary mode).
            errors: How to handle encoding errors (ignored in binary mode).
            
        Returns:
            The file contents as a string or bytes.
        """
        path = self.ensure_path_in_base(path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        
        if not path.is_file():
            raise IsADirectoryError(f"Path is a directory: {path}")
        
        mode = "rb" if binary else "r"
        with open(path, mode, encoding=None if binary else encoding, errors=errors) as f:
            return f.read()
    
    async def read_file_async(
        self, 
        path: Union[str, Path], 
        binary: bool = False,
        encoding: str = "utf-8",
        errors: str = "strict",
    ) -> Union[str, bytes]:
        """Asynchronously read the contents of a file."""
        return await asyncio.get_event_loop().run_in_executor(
            None, self.read_file, path, binary, encoding, errors
        )
    
    def write_file(
        self,
        path: Union[str, Path],
        content: Union[str, bytes],
        binary: Optional[bool] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        append: bool = False,
        create_parents: bool = True,
    ) -> Path:
        """Write content to a file.
        
        Args:
            path: Path to the file.
            content: Content to write.
            binary: Whether to write in binary mode. If None, autodetect based on content.
            encoding: Text encoding to use (ignored in binary mode).
            errors: How to handle encoding errors (ignored in binary mode).
            append: Whether to append to the file if it exists.
            create_parents: Whether to create parent directories if they don't exist.
            
        Returns:
            Path to the written file.
        """
        path = self.resolve_path(path)
        
        if binary is None:
            binary = isinstance(content, bytes)
        
        if create_parents:
            path.parent.mkdir(parents=True, exist_ok=True)
        
        mode = "ab" if append and binary else "a" if append else "wb" if binary else "w"
        
        with open(
            path, 
            mode, 
            encoding=None if binary else encoding, 
            errors=errors
        ) as f:
            f.write(content)
        
        return path
    
    async def write_file_async(
        self,
        path: Union[str, Path],
        content: Union[str, bytes],
        binary: Optional[bool] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        append: bool = False,
        create_parents: bool = True,
    ) -> Path:
        """Asynchronously write content to a file."""
        return await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: self.write_file(
                path, content, binary, encoding, errors, append, create_parents
            )
        )
    
    def create_file(
        self,
        path: Union[str, Path],
        content: Union[str, bytes, None] = None,
        binary: Optional[bool] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        overwrite: bool = False,
    ) -> Path:
        """Create a new file with the given content.
        
        Args:
            path: Path to the file.
            content: Content to write to the file. If None, creates an empty file.
            binary: Whether to write in binary mode. If None, autodetect based on content.
            encoding: Text encoding to use (ignored in binary mode).
            errors: How to handle encoding errors (ignored in binary mode).
            overwrite: Whether to overwrite an existing file.
            
        Returns:
            Path to the created file.
            
        Raises:
            FileExistsError: If the file already exists and overwrite is False.
        """
        path = self.resolve_path(path)
        
        if path.exists() and not overwrite:
            raise FileExistsError(f"File already exists: {path}")
        
        if content is not None:
            return self.write_file(
                path, content, binary=binary, encoding=encoding, errors=errors
            )
        
        # Create an empty file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
        return path
    
    async def create_file_async(
        self,
        path: Union[str, Path],
        content: Union[str, bytes, None] = None,
        binary: Optional[bool] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        overwrite: bool = False,
    ) -> Path:
        """Asynchronously create a new file with the given content."""
        return await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: self.create_file(
                path, content, binary, encoding, errors, overwrite
            )
        )
    
    def delete_file(self, path: Union[str, Path], missing_ok: bool = True) -> bool:
        """Delete a file.
        
        Args:
            path: Path to the file.
            missing_ok: If False, raise FileNotFoundError if the file doesn't exist.
            
        Returns:
            True if the file was deleted, False if it didn't exist and missing_ok is True.
        """
        path = self.resolve_path(path)
        
        try:
            path.unlink()
            return True
        except FileNotFoundError:
            if not missing_ok:
                raise
            return False
    
    async def delete_file_async(
        self, path: Union[str, Path], missing_ok: bool = True
    ) -> bool:
        """Asynchronously delete a file."""
        return await asyncio.get_event_loop().run_in_executor(
            None, self.delete_file, path, missing_ok
        )
    
    def create_directory(
        self, path: Union[str, Path], parents: bool = True, exist_ok: bool = True
    ) -> Path:
        """Create a directory.
        
        Args:
            path: Path to the directory.
            parents: If True, create parent directories as needed.
            exist_ok: If False, raise FileExistsError if the directory exists.
            
        Returns:
            Path to the created directory.
        """
        path = self.resolve_path(path)
        path.mkdir(parents=parents, exist_ok=exist_ok)
        return path
    
    async def create_directory_async(
        self, path: Union[str, Path], parents: bool = True, exist_ok: bool = True
    ) -> Path:
        """Asynchronously create a directory."""
        return await asyncio.get_event_loop().run_in_executor(
            None, self.create_directory, path, parents, exist_ok
        )
    
    def delete_directory(
        self, path: Union[str, Path], recursive: bool = True, missing_ok: bool = True
    ) -> bool:
        """Delete a directory.
        
        Args:
            path: Path to the directory.
            recursive: If True, remove directories and their contents recursively.
            missing_ok: If False, raise FileNotFoundError if the directory doesn't exist.
            
        Returns:
            True if the directory was deleted, False if it didn't exist and missing_ok is True.
        """
        path = self.resolve_path(path)
        
        try:
            if recursive:
                shutil.rmtree(path)
            else:
                path.rmdir()
            return True
        except FileNotFoundError:
            if not missing_ok:
                raise
            return False
    
    async def delete_directory_async(
        self, path: Union[str, Path], recursive: bool = True, missing_ok: bool = True
    ) -> bool:
        """Asynchronously delete a directory."""
        return await asyncio.get_event_loop().run_in_executor(
            None, self.delete_directory, path, recursive, missing_ok
        )
    
    def list_directory(
        self, 
        path: Optional[Union[str, Path]] = None, 
        pattern: str = "*",
        recursive: bool = False,
        include_dirs: bool = True,
        include_files: bool = True,
    ) -> List[Path]:
        """List contents of a directory.
        
        Args:
            path: Path to the directory. If None, use the base directory.
            pattern: Glob pattern to match filenames.
            recursive: If True, search recursively in subdirectories.
            include_dirs: If True, include directories in the results.
            include_files: If True, include files in the results.
            
        Returns:
            List of paths to the directory contents.
        """
        if path is None:
            path = self.base_dir
        else:
            path = self.resolve_path(path)
        
        if not path.is_dir():
            raise NotADirectoryError(f"Not a directory: {path}")
        
        if recursive:
            paths = list(path.rglob(pattern))
        else:
            paths = list(path.glob(pattern))
        
        result = []
        for p in paths:
            if p == path:
                continue  # Skip the directory itself
            if p.is_dir() and include_dirs:
                result.append(p)
            elif p.is_file() and include_files:
                result.append(p)
        
        return sorted(result)
    
    async def list_directory_async(
        self, 
        path: Optional[Union[str, Path]] = None, 
        pattern: str = "*",
        recursive: bool = False,
        include_dirs: bool = True,
        include_files: bool = True,
    ) -> List[Path]:
        """Asynchronously list contents of a directory."""
        return await asyncio.get_event_loop().run_in_executor(
            None,
            self.list_directory,
            path,
            pattern,
            recursive,
            include_dirs,
            include_files,
        )
    
    def get_file_info(self, path: Union[str, Path]) -> FileInfo:
        """Get information about a file."""
        return FileInfo.from_path(self.resolve_path(path))
    
    async def get_file_info_async(self, path: Union[str, Path]) -> FileInfo:
        """Asynchronously get information about a file."""
        return await asyncio.get_event_loop().run_in_executor(
            None, self.get_file_info, path
        )
    
    def copy_file(
        self,
        src: Union[str, Path],
        dst: Union[str, Path],
        overwrite: bool = False,
        preserve_metadata: bool = True,
    ) -> Path:
        """Copy a file.
        
        Args:
            src: Source file path.
            dst: Destination file path.
            overwrite: If True, overwrite the destination file if it exists.
            preserve_metadata: If True, preserve file metadata (timestamps, permissions).
            
        Returns:
            Path to the destination file.
        """
        src = self.resolve_path(src)
        dst = self.resolve_path(dst)
        
        if not src.exists():
            raise FileNotFoundError(f"Source file not found: {src}")
        
        if src.is_dir():
            raise IsADirectoryError(f"Source is a directory: {src}")
        
        if dst.exists():
            if dst.is_dir():
                dst = dst / src.name
            elif not overwrite:
                raise FileExistsError(f"Destination file exists: {dst}")
        
        dst.parent.mkdir(parents=True, exist_ok=True)
        
        if preserve_metadata:
            shutil.copy2(src, dst)
        else:
            shutil.copy(src, dst)
        
        return dst
    
    async def copy_file_async(
        self,
        src: Union[str, Path],
        dst: Union[str, Path],
        overwrite: bool = False,
        preserve_metadata: bool = True,
    ) -> Path:
        """Asynchronously copy a file."""
        return await asyncio.get_event_loop().run_in_executor(
            None, self.copy_file, src, dst, overwrite, preserve_metadata
        )
    
    def move_file(
        self,
        src: Union[str, Path],
        dst: Union[str, Path],
        overwrite: bool = False,
    ) -> Path:
        """Move or rename a file.
        
        Args:
            src: Source file path.
            dst: Destination file path.
            overwrite: If True, overwrite the destination file if it exists.
            
        Returns:
            Path to the destination file.
        """
        src = self.resolve_path(src)
        dst = self.resolve_path(dst)
        
        if not src.exists():
            raise FileNotFoundError(f"Source file not found: {src}")
        
        if src.is_dir():
            raise IsADirectoryError(f"Source is a directory: {src}")
        
        if dst.exists():
            if dst.is_dir():
                dst = dst / src.name
            elif not overwrite:
                raise FileExistsError(f"Destination file exists: {dst}")
            else:
                dst.unlink()
        
        dst.parent.mkdir(parents=True, exist_ok=True)
        src.replace(dst)
        
        return dst
    
    async def move_file_async(
        self,
        src: Union[str, Path],
        dst: Union[str, Path],
        overwrite: bool = False,
    ) -> Path:
        """Asynchronously move or rename a file."""
        return await asyncio.get_event_loop().run_in_executor(
            None, self.move_file, src, dst, overwrite
        )
    
    def find_files(
        self,
        pattern: str = "*",
        directory: Optional[Union[str, Path]] = None,
        recursive: bool = True,
        include_dirs: bool = False,
        include_files: bool = True,
        match_case: bool = False,
    ) -> List[Path]:
        """Find files matching a pattern.
        
        Args:
            pattern: Glob pattern to match filenames.
            directory: Directory to search in. If None, use the base directory.
            recursive: If True, search recursively in subdirectories.
            include_dirs: If True, include directories in the results.
            include_files: If True, include files in the results.
            match_case: If True, perform case-sensitive matching.
            
        Returns:
            List of matching paths.
        """
        if directory is None:
            directory = self.base_dir
        else:
            directory = self.resolve_path(directory)
        
        if not directory.is_dir():
            raise NotADirectoryError(f"Not a directory: {directory}")
        
        if recursive:
            paths = list(directory.rglob(pattern) if match_case else 
                         directory.glob(f"**/{pattern}"))
        else:
            paths = list(directory.glob(pattern) if match_case else 
                        [p for p in directory.iterdir() 
                         if p.match(pattern) or 
                            (not match_case and p.name.lower() == pattern.lower())])
        
        result = []
        for p in paths:
            if p.is_dir() and include_dirs:
                result.append(p)
            elif p.is_file() and include_files:
                result.append(p)
        
        return sorted(result)
    
    async def find_files_async(
        self,
        pattern: str = "*",
        directory: Optional[Union[str, Path]] = None,
        recursive: bool = True,
        include_dirs: bool = False,
        include_files: bool = True,
        match_case: bool = False,
    ) -> List[Path]:
        """Asynchronously find files matching a pattern."""
        return await asyncio.get_event_loop().run_in_executor(
            None,
            self.find_files,
            pattern,
            directory,
            recursive,
            include_dirs,
            include_files,
            match_case,
        )
    
    def get_file_checksum(self, path: Union[str, Path], algorithm: str = "sha256") -> str:
        """Calculate the checksum of a file.
        
        Args:
            path: Path to the file.
            algorithm: Hash algorithm to use (e.g., 'md5', 'sha1', 'sha256').
            
        Returns:
            The hexadecimal digest of the file's hash.
        """
        path = self.resolve_path(path)
        return get_file_checksum(path, algorithm)
    
    async def get_file_checksum_async(
        self, path: Union[str, Path], algorithm: str = "sha256"
    ) -> str:
        """Asynchronously calculate the checksum of a file."""
        return await asyncio.get_event_loop().run_in_executor(
            None, self.get_file_checksum, path, algorithm
        )
    
    def get_mime_type(self, path: Union[str, Path]) -> str:
        """Get the MIME type of a file.
        
        Args:
            path: Path to the file.
            
        Returns:
            The MIME type as a string (e.g., 'text/plain', 'image/png').
        """
        import mimetypes
        path = self.resolve_path(path)
        mime_type, _ = mimetypes.guess_type(path)
        return mime_type or "application/octet-stream"
    
    async def get_mime_type_async(self, path: Union[str, Path]) -> str:
        """Asynchronously get the MIME type of a file."""
        return await asyncio.get_event_loop().run_in_executor(
            None, self.get_mime_type, path
        )
    
    def is_text_file(self, path: Union[str, Path]) -> bool:
        """Check if a file is a text file based on its extension.
        
        Args:
            path: Path to the file.
            
        Returns:
            True if the file is a text file, False otherwise.
        """
        path = Path(path)
        return path.suffix.lower() in TEXT_FILE_EXTS
    
    def is_code_file(self, path: Union[str, Path]) -> bool:
        """Check if a file is a source code file based on its extension."""
        path = Path(path)
        return path.suffix.lower() in CODE_FILE_EXTS
    
    def is_config_file(self, path: Union[str, Path]) -> bool:
        """Check if a file is a configuration file based on its extension."""
        path = Path(path)
        return path.suffix.lower() in CONFIG_FILE_EXTS or path.name.lower() in {
            ".gitignore",
            ".dockerignore",
            ".editorconfig",
            "docker-compose.yml",
            "docker-compose.yaml",
        }
    
    def get_file_extension(self, path: Union[str, Path]) -> str:
        """Get the file extension in lowercase."""
        return Path(path).suffix.lower()
    
    def get_file_size(self, path: Union[str, Path]) -> int:
        """Get the size of a file in bytes."""
        return self.resolve_path(path).stat().st_size
    
    def get_file_modified_time(self, path: Union[str, Path]) -> float:
        """Get the last modified time of a file as a timestamp."""
        return self.resolve_path(path).stat().st_mtime
    
    def get_file_created_time(self, path: Union[str, Path]) -> float:
        """Get the creation time of a file as a timestamp."""
        return self.resolve_path(path).stat().st_ctime
    
    def get_file_permissions(self, path: Union[str, Path]) -> int:
        """Get the file permissions as an integer (e.g., 0o644)."""
        return self.resolve_path(path).stat().st_mode & 0o777
    
    def set_file_permissions(self, path: Union[str, Path], mode: int) -> None:
        """Set the file permissions."""
        self.resolve_path(path).chmod(mode)
    
    def get_file_owner(self, path: Union[str, Path]) -> Tuple[int, int]:
        """Get the owner and group IDs of a file."""
        stat = self.resolve_path(path).stat()
        return (stat.st_uid, stat.st_gid)
    
    def set_file_owner(
        self, path: Union[str, Path], uid: Optional[int] = None, gid: Optional[int] = None
    ) -> None:
        """Set the owner and/or group of a file."""
        import os
        
        path = self.resolve_path(path)
        if hasattr(os, "chown"):  # Unix-like systems
            current_uid, current_gid = self.get_file_owner(path)
            os.chown(
                path,
                uid if uid is not None else current_uid,
                gid if gid is not None else current_gid,
            )
        # On Windows, this would require admin privileges and win32security
    
    def get_file_encoding(self, path: Union[str, Path]) -> str:
        """Detect the text encoding of a file."""
        import chardet
        
        path = self.resolve_path(path)
        with open(path, "rb") as f:
            raw_data = f.read(1024)  # Read first 1KB for detection
            result = chardet.detect(raw_data)
            return result["encoding"] or "utf-8"
    
    def is_binary_file(self, path: Union[str, Path]) -> bool:
        """Check if a file is binary (as opposed to text)."""
        try:
            with open(self.resolve_path(path), "rb") as f:
                # Read first 1024 bytes to check for null bytes
                chunk = f.read(1024)
                return b"\x00" in chunk
        except:
            return True
    
    def get_line_count(self, path: Union[str, Path]) -> int:
        """Count the number of lines in a text file."""
        path = self.resolve_path(path)
        with open(path, "rb") as f:
            return sum(1 for _ in f)
    
    def get_word_count(self, path: Union[str, Path]) -> int:
        """Count the number of words in a text file."""
        import re
        
        path = self.resolve_path(path)
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return len(re.findall(r'\w+', f.read()))
    
    def get_character_count(self, path: Union[str, Path]) -> int:
        """Count the number of characters in a text file."""
        path = self.resolve_path(path)
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return len(f.read())
    
    def get_file_info(self, path: Union[str, Path]) -> Dict[str, Any]:
        """Get detailed information about a file."""
        path = self.resolve_path(path)
        stat = path.stat()
        
        return {
            "path": str(path),
            "name": path.name,
            "parent": str(path.parent),
            "stem": path.stem,
            "suffix": path.suffix,
            "suffixes": path.suffixes,
            "size": stat.st_size,
            "size_human": self._format_size(stat.st_size),
            "created": stat.st_ctime,
            "created_iso": datetime.fromtimestamp(stat.st_ctime).isoformat(),
            "modified": stat.st_mtime,
            "modified_iso": datetime.fromtimestamp(stat.st_mtime).isoformat(),
            "accessed": stat.st_atime,
            "accessed_iso": datetime.fromtimestamp(stat.st_atime).isoformat(),
            "is_dir": path.is_dir(),
            "is_file": path.is_file(),
            "is_symlink": path.is_symlink(),
            "is_absolute": path.is_absolute(),
            "exists": path.exists(),
            "mime_type": self.get_mime_type(path) if path.is_file() else None,
            "is_text": self.is_text_file(path) if path.is_file() else None,
            "is_binary": self.is_binary_file(path) if path.is_file() else None,
            "line_count": self.get_line_count(path) if path.is_file() and not self.is_binary_file(path) else None,
            "word_count": self.get_word_count(path) if path.is_file() and not self.is_binary_file(path) else None,
            "character_count": self.get_character_count(path) if path.is_file() and not self.is_binary_file(path) else None,
            "permissions": oct(stat.st_mode & 0o777),
            "owner": self.get_file_owner(path)[0],
            "group": self.get_file_owner(path)[1],
        }
    
    def _format_size(self, size_bytes: int) -> str:
        """Format a size in bytes to a human-readable string."""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB', 'PB']:
            if size_bytes < 1024.0 or unit == 'PB':
                break
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} {unit}"
