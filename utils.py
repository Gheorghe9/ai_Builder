"""
Utility functions and helpers for AI Mentor Pro.
"""

import asyncio
import functools
import inspect
import json
import logging
import os
import re
import time
import uuid
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import (
    Any,
    AsyncGenerator,
    Awaitable,
    Callable,
    Dict,
    List,
    Optional,
    Tuple,
    TypeVar,
    Union,
    cast,
)

from pydantic import BaseModel, ValidationError
from typing_extensions import ParamSpec, TypeGuard

T = TypeVar("T")
P = ParamSpec("P")
R = TypeVar("R")

logger = logging.getLogger(__name__)


def is_valid_uuid(uuid_str: str) -> bool:
    """Check if a string is a valid UUID."""
    try:
        uuid.UUID(uuid_str)
        return True
    except (ValueError, AttributeError):
        return False


def format_timestamp(timestamp: Optional[float] = None) -> str:
    """Format a timestamp as an ISO 8601 string.
    
    Args:
        timestamp: Unix timestamp. If None, uses current time.
        
    Returns:
        ISO 8601 formatted timestamp string.
    """
    if timestamp is None:
        timestamp = time.time()
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat()


def parse_timestamp(iso_str: str) -> float:
    """Parse an ISO 8601 timestamp to a Unix timestamp.
    
    Args:
        iso_str: ISO 8601 formatted timestamp string.
        
    Returns:
        Unix timestamp (seconds since epoch).
        
    Raises:
        ValueError: If the input string is not a valid ISO 8601 timestamp.
    """
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.timestamp()
    except (ValueError, TypeError) as e:
        raise ValueError(f"Invalid ISO 8601 timestamp: {iso_str}") from e


def safe_json_loads(json_str: str) -> Any:
    """Safely parse a JSON string, returning None on failure."""
    try:
        return json.loads(json_str)
    except (json.JSONDecodeError, TypeError):
        return None


def to_camel_case(snake_str: str) -> str:
    """Convert snake_case to camelCase."""
    components = snake_str.split("_")
    return components[0] + "".join(x.title() for x in components[1:])


def to_snake_case(camel_str: str) -> str:
    """Convert camelCase to snake_case."""
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", camel_str).lower()


def dict_to_camel_case(d: Dict[str, Any]) -> Dict[str, Any]:
    """Convert dictionary keys from snake_case to camelCase."""
    return {to_camel_case(k): v for k, v in d.items()}


def dict_to_snake_case(d: Dict[str, Any]) -> Dict[str, Any]:
    """Convert dictionary keys from camelCase to snake_case."""
    return {to_snake_case(k): v for k, v in d.items()}


def is_dict_of_str_any(value: Any) -> TypeGuard[Dict[str, Any]]:
    """Type guard for Dict[str, Any]."""
    return isinstance(value, dict) and all(isinstance(k, str) for k in value.keys())


def ensure_directory(path: Union[str, Path]) -> Path:
    """Ensure a directory exists, creating it if necessary.
    
    Args:
        path: Directory path.
        
    Returns:
        Path object for the directory.
    """
    path = Path(path).expanduser().resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_file_checksum(file_path: Union[str, Path], algorithm: str = "sha256") -> str:
    """Calculate a file checksum.
    
    Args:
        file_path: Path to the file.
        algorithm: Hash algorithm to use (e.g., 'md5', 'sha1', 'sha256').
        
    Returns:
        Hex digest of the file's hash.
    """
    import hashlib
    
    file_path = Path(file_path)
    if not file_path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    hash_func = getattr(hashlib, algorithm, hashlib.sha256)
    h = hash_func()
    
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            h.update(chunk)
    
    return h.hexdigest()


def get_size_in_mb(path: Union[str, Path]) -> float:
    """Get the size of a file or directory in megabytes."""
    path = Path(path)
    if path.is_file():
        return path.stat().st_size / (1024 * 1024)
    elif path.is_dir():
        return sum(f.stat().st_size for f in path.glob("**/*") if f.is_file()) / (1024 * 1024)
    return 0.0


def get_relative_path(base: Union[str, Path], target: Union[str, Path]) -> str:
    """Get the relative path from base to target."""
    base = Path(base).resolve()
    target = Path(target).resolve()
    return str(target.relative_to(base))


def is_subpath(base: Union[str, Path], target: Union[str, Path]) -> bool:
    """Check if target is a subpath of base."""
    try:
        base = Path(base).resolve()
        target = Path(target).resolve()
        return base in target.parents or base == target
    except (ValueError, RuntimeError):
        return False


# Async utilities

def async_retry(
    max_retries: int = 3,
    backoff: Callable[[int], float] = lambda x: 2 ** x,
    exceptions: Tuple[Exception, ...] = (Exception,),
):
    """Retry decorator for async functions with exponential backoff.
    
    Args:
        max_retries: Maximum number of retry attempts.
        backoff: Function that takes the retry count and returns the delay in seconds.
        exceptions: Tuple of exceptions to catch and retry on.
    """
    def decorator(func: Callable[P, Awaitable[T]]) -> Callable[P, Awaitable[T]]:
        @functools.wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt == max_retries:
                        break
                        
                    delay = backoff(attempt)
                    logger.warning(
                        f"Attempt {attempt + 1} failed: {e}. Retrying in {delay:.2f}s..."
                    )
                    await asyncio.sleep(delay)
            
            raise last_exception  # type: ignore
            
        return wrapper
    return decorator


def exponential_backoff(
    initial_delay: float = 1.0, 
    max_delay: float = 60.0, 
    factor: float = 2.0,
    jitter: float = 0.1,
) -> Callable[[int], float]:
    """Create an exponential backoff function.
    
    Args:
        initial_delay: Initial delay in seconds.
        max_delay: Maximum delay in seconds.
        factor: Multiplicative factor for the delay.
        jitter: Random jitter factor (0-1).
        
    Returns:
        A function that takes a retry count and returns a delay in seconds.
    """
    import random
    
    def backoff(retry_count: int) -> float:
        if retry_count < 0:
            retry_count = 0
            
        delay = min(initial_delay * (factor ** retry_count), max_delay)
        jitter_amount = delay * jitter * random.uniform(-1, 1)
        return max(0.1, delay + jitter_amount)
    
    return backoff


@asynccontextmanager
async def async_timeout(seconds: float) -> AsyncGenerator[None, None]:
    """Async context manager that times out after the given number of seconds."""
    try:
        await asyncio.wait_for(asyncio.Event().wait(), timeout=seconds)
        raise asyncio.TimeoutError()
    except asyncio.TimeoutError:
        pass
    finally:
        yield


def run_async(coro):
    """Run an async function in the current event loop or a new one."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    return loop.run_until_complete(coro)


# Type checking and validation

def is_list_of_type(value: Any, item_type: type) -> TypeGuard[list]:
    """Check if a value is a list with items of the specified type."""
    return isinstance(value, list) and all(isinstance(item, item_type) for item in value)


def validate_model(model_class: type[BaseModel], data: Any) -> BaseModel:
    """Validate data against a Pydantic model."""
    if isinstance(data, model_class):
        return data
    
    if not isinstance(data, (dict, list, str, int, float, bool)) and data is not None:
        try:
            data = dict(data)
        except (TypeError, ValueError) as e:
            raise ValueError(f"Cannot convert {type(data)} to dict: {e}")
    
    try:
        return model_class.parse_obj(data)
    except ValidationError as e:
        raise ValueError(f"Validation error: {e}")


# File and directory utilities

def ensure_file_directory(file_path: Union[str, Path]) -> Path:
    """Ensure the directory containing a file exists."""
    file_path = Path(file_path).resolve()
    file_path.parent.mkdir(parents=True, exist_ok=True)
    return file_path


def find_files(
    directory: Union[str, Path],
    patterns: Union[str, List[str]] = "*",
    recursive: bool = True,
) -> List[Path]:
    """Find files matching the given patterns in a directory."""
    directory = Path(directory).resolve()
    
    if isinstance(patterns, str):
        patterns = [patterns]
    
    files = set()
    
    for pattern in patterns:
        if recursive:
            files.update(directory.rglob(pattern))
        else:
            files.update(directory.glob(pattern))
    
    return sorted(files)


def clean_filename(filename: str) -> str:
    """Clean a string to be used as a filename."""
    # Replace invalid characters with underscores
    filename = re.sub(r'[\\/*?:"<>|]', "_", filename)
    # Remove leading/trailing spaces and dots
    filename = filename.strip(" .")
    # Replace multiple spaces with a single underscore
    filename = re.sub(r'\s+', "_", filename)
    return filename


# Environment variables

def get_env_bool(key: str, default: bool = False) -> bool:
    """Get a boolean value from an environment variable."""
    value = os.getenv(key, "").lower()
    if value in ("true", "t", "1", "yes", "y"):
        return True
    elif value in ("false", "f", "0", "no", "n", ""):
        return False
    else:
        return default


def get_env_int(key: str, default: int = 0) -> int:
    """Get an integer value from an environment variable."""
    try:
        return int(os.getenv(key, str(default)))
    except (ValueError, TypeError):
        return default


def get_env_float(key: str, default: float = 0.0) -> float:
    """Get a float value from an environment variable."""
    try:
        return float(os.getenv(key, str(default)))
    except (ValueError, TypeError):
        return default


def get_env_list(key: str, separator: str = ",", default: Optional[List[str]] = None) -> List[str]:
    """Get a list of strings from an environment variable."""
    if default is None:
        default = []
    
    value = os.getenv(key, "")
    if not value:
        return default
    
    return [item.strip() for item in value.split(separator) if item.strip()]


def get_app_dir() -> Path:
    """Get the application data directory."""
    if os.name == 'nt':  # Windows
        app_dir = Path(os.getenv('APPDATA', '~')) / 'ai_mentor'
    else:  # Unix-like
        app_dir = Path.home() / '.ai_mentor'
    
    return ensure_directory(app_dir)


def setup_logging(verbose: bool = False, log_file: Optional[Path] = None) -> None:
    """Setup logging configuration."""
    level = logging.DEBUG if verbose else logging.INFO
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Setup root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # File handler if specified
    if log_file:
        ensure_file_directory(log_file)
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
