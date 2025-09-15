"""
Advanced file operations for AI Mentor Pro with enhanced functionality.
"""

import asyncio
import hashlib
import logging
import mimetypes
import os
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, List, Optional, Set, Tuple, Union

import aiofiles
import aiofiles.os
import filetype
from fastapi import UploadFile
from fastapi.datastructures import Headers
from filelock import FileLock
from rich.progress import Progress, SpinnerColumn, TextColumn

from ai_mentor.utils import get_app_dir, setup_logging

logger = logging.getLogger(__name__)

class AdvancedFileOperations:
    """Advanced file operations with async support and enhanced features."""
    
    def __init__(self, max_workers: int = 4):
        self.max_workers = max_workers
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.lock = asyncio.Lock()
        self.file_locks: Dict[str, FileLock] = {}
        
    async def __aenter__(self):
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
        
    async def close(self):
        """Clean up resources."""
        self.executor.shutdown(wait=True)
        
    def _get_file_lock(self, filepath: Union[str, Path]) -> FileLock:
        """Get or create a file lock for the given path."""
        path = str(Path(filepath).absolute())
        if path not in self.file_locks:
            self.file_locks[path] = FileLock(f"{path}.lock")
        return self.file_locks[path]
    
    async def calculate_file_hash(
        self, 
        filepath: Union[str, Path], 
        algorithm: str = "sha256",
        chunk_size: int = 65536
    ) -> str:
        """Calculate file hash asynchronously."""
        hash_func = getattr(hashlib, algorithm)()
        
        async with aiofiles.open(filepath, "rb") as f:
            while chunk := await f.read(chunk_size):
                hash_func.update(chunk)
                
        return hash_func.hexdigest()
    
    async def get_file_info(self, filepath: Union[str, Path]) -> Dict[str, Any]:
        """Get detailed file information."""
        path = Path(filepath)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {filepath}")
            
        stat = await aiofiles.os.stat(path)
        mime_type, _ = mimetypes.guess_type(str(path))
        
        # Try to get more specific file type info
        file_type = filetype.guess(str(path))
        
        return {
            "path": str(path.absolute()),
            "name": path.name,
            "size": stat.st_size,
            "created": stat.st_ctime,
            "modified": stat.st_mtime,
            "mime_type": mime_type,
            "file_type": file_type.extension if file_type else None,
            "mime_encoding": file_type.mime if file_type else None,
            "is_dir": path.is_dir(),
            "is_file": path.is_file(),
            "is_symlink": path.is_symlink(),
            "hash_sha256": await self.calculate_file_hash(path) if path.is_file() else None,
        }
    
    async def safe_write(
        self, 
        filepath: Union[str, Path], 
        content: Union[str, bytes],
        mode: str = "w",
        encoding: str = "utf-8",
        backup: bool = True
    ) -> None:
        """Safely write to a file with atomic write and backup."""
        path = Path(filepath)
        temp_path = path.with_suffix(f".{os.getpid()}.tmp")
        
        # Ensure parent directory exists
        path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write to temp file first
        if "b" in mode:
            if not isinstance(content, bytes):
                content = content.encode(encoding)
            async with aiofiles.open(temp_path, "wb") as f:
                await f.write(content)
        else:
            if not isinstance(content, str):
                content = content.decode(encoding)
            async with aiofiles.open(temp_path, "w", encoding=encoding) as f:
                await f.write(content)
        
        # Create backup if file exists and backup is True
        if path.exists() and backup:
            backup_path = path.with_suffix(f"{path.suffix}.bak")
            await aiofiles.os.replace(path, backup_path)
        
        # Atomic rename
        await aiofiles.os.replace(temp_path, path)
    
    async def process_large_file(
        self,
        filepath: Union[str, Path],
        process_func: callable,
        chunk_size: int = 1024 * 1024,  # 1MB chunks
        **kwargs
    ) -> Any:
        """Process a large file in chunks asynchronously."""
        path = Path(filepath)
        if not path.is_file():
            raise ValueError(f"Not a file: {filepath}")
            
        results = []
        position = 0
        
        async with aiofiles.open(path, "rb") as f:
            while chunk := await f.read(chunk_size):
                result = await asyncio.get_event_loop().run_in_executor(
                    self.executor,
                    process_func,
                    chunk,
                    position,
                    **kwargs
                )
                if result is not None:
                    results.append(result)
                position += len(chunk)
                
        return results
    
    async def find_duplicate_files(
        self, 
        directory: Union[str, Path],
        extensions: Optional[List[str]] = None,
        min_size: int = 1024  # 1KB minimum size
    ) -> Dict[str, List[str]]:
        """Find duplicate files by content hash.
        
        Args:
            directory: Directory to search in
            extensions: Optional list of file extensions to include
            min_size: Minimum file size in bytes to consider
            
        Returns:
            Dict mapping file hashes to lists of duplicate file paths
        """
        directory = Path(directory)
        if not directory.is_dir():
            raise NotADirectoryError(f"Directory not found: {directory}")
            
        file_hashes: Dict[str, List[str]] = {}
        
        async for filepath in self.walk_files(directory, extensions=extensions):
            try:
                if filepath.stat().st_size >= min_size:
                    file_hash = await self.calculate_file_hash(filepath)
                    if file_hash not in file_hashes:
                        file_hashes[file_hash] = []
                    file_hashes[file_hash].append(str(filepath))
            except (OSError, PermissionError) as e:
                logger.warning(f"Error processing {filepath}: {e}")
                
        # Filter out non-duplicates
        return {h: paths for h, paths in file_hashes.items() if len(paths) > 1}
    
    async def walk_files(
        self, 
        directory: Union[str, Path],
        extensions: Optional[List[str]] = None,
        exclude_dirs: Optional[List[str]] = None
    ) -> AsyncGenerator[Path, None]:
        """Asynchronously walk directory and yield file paths."""
        directory = Path(directory)
        if not directory.is_dir():
            raise NotADirectoryError(f"Directory not found: {directory}")
            
        extensions = {ext.lower() for ext in extensions} if extensions else None
        exclude_dirs = set(exclude_dirs) if exclude_dirs else set()
        
        for root, dirs, files in os.walk(directory):
            # Skip excluded directories
            dirs[:] = [d for d in dirs if d not in exclude_dirs]
            
            for file in files:
                if extensions is None or file.lower().endswith(tuple(extensions)):
                    yield Path(root) / file
    
    async def process_upload(
        self,
        upload_file: UploadFile,
        destination: Union[str, Path],
        chunk_size: int = 1024 * 1024  # 1MB chunks
    ) -> Dict[str, Any]:
        """Process file upload with progress tracking."""
        destination = Path(destination)
        if not destination.parent.exists():
            destination.parent.mkdir(parents=True, exist_ok=True)
            
        total_size = 0
        file_hash = hashlib.sha256()
        
        with Progress(
            SpinnerColumn(),
            "•",
            "[progress.percentage]{task.percentage:>3.0f}%",
            "•",
            "[progress.download]{task.completed}/{task.total} bytes",
            "•",
            "[progress.speed]{task.speed}",
            transient=True,
        ) as progress:
            task = progress.add_task(
                f"Uploading {upload_file.filename}...",
                total=int(upload_file.headers.get("content-length", 0)),
            )
            
            async with aiofiles.open(destination, "wb") as f:
                while chunk := await upload_file.read(chunk_size):
                    file_hash.update(chunk)
                    await f.write(chunk)
                    progress.update(task, advance=len(chunk))
                    
        file_info = await self.get_file_info(destination)
        file_info["hash"] = file_hash.hexdigest()
        
        return file_info
    
    async def create_zip_archive(
        self,
        source_dir: Union[str, Path],
        output_path: Optional[Union[str, Path]] = None,
        exclude: Optional[List[str]] = None
    ) -> Path:
        """Create a zip archive of a directory asynchronously."""
        import zipfile
        
        source_dir = Path(source_dir)
        if not output_path:
            output_path = source_dir.with_suffix(".zip")
        else:
            output_path = Path(output_path)
            
        exclude = set(exclude or [])
        
        def _add_to_zip(zipf: zipfile.ZipFile, path: Path, arcname: str) -> None:
            """Helper to add files to zip."""
            if any(part in exclude for part in path.parts):
                return
                
            if path.is_file():
                zipf.write(path, arcname)
            elif path.is_dir():
                zipf.write(path, arcname)
                for child in path.iterdir():
                    _add_to_zip(zipf, child, f"{arcname}/{child.name}")
        
        with zipfile.ZipFile(
            output_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6
        ) as zipf:
            await asyncio.get_event_loop().run_in_executor(
                self.executor,
                _add_to_zip,
                zipf,
                source_dir,
                source_dir.name
            )
            
        return output_path
    
    async def search_in_files(
        self,
        search_dir: Union[str, Path],
        search_term: str,
        file_pattern: str = "*.*",
        case_sensitive: bool = False,
        max_results: int = 100
    ) -> List[Dict[str, Any]]:
        """Search for text in files asynchronously."""
        search_dir = Path(search_dir)
        results = []
        
        if not case_sensitive:
            search_term = search_term.lower()
            
        async for filepath in self.walk_files(search_dir):
            if not filepath.match(file_pattern):
                continue
                
            try:
                async with aiofiles.open(filepath, "r", errors="ignore") as f:
                    content = await f.read()
                    
                    if not case_sensitive:
                        content = content.lower()
                        
                    if search_term in content:
                        results.append({
                            "file": str(filepath),
                            "matches": content.count(search_term)
                        })
                        
                        if len(results) >= max_results:
                            break
                            
            except (UnicodeDecodeError, PermissionError) as e:
                logger.debug(f"Could not read {filepath}: {e}")
                
        return results
