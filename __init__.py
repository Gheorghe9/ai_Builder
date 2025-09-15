"""
AI Mentor Pro - Advanced AI Assistant for Developers

A comprehensive AI assistant that helps with file management, code quality,
and development workflows through natural language processing and automation.
"""

__version__ = "0.1.0"
__author__ = "AI Mentor Team"
__license__ = "MIT"

import logging
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("ai_mentor.log"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Create necessary directories
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
MODELS_DIR = BASE_DIR / "models"

for directory in [DATA_DIR, LOGS_DIR, MODELS_DIR]:
    directory.mkdir(exist_ok=True, parents=True)

# Import core components
from .config import settings  # noqa: E402
from .core.database import DatabaseManager  # noqa: E402
from .core.llm import LLMClient  # noqa: E402
from .tools.file_operations import FileManager  # noqa: E402

# Initialize core components
db = DatabaseManager(settings.db_path)
llm_client = LLMClient(settings.ollama_base_url, settings.ollama_model)
file_manager = FileManager()

# Export public API
__all__ = [
    "settings",
    "db",
    "llm_client",
    "file_manager",
    "logger"
]
