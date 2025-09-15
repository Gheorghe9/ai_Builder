"""
Configuration settings for AI Mentor Pro.
"""

import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings # pyright: ignore[reportMissingImports]


class Settings(BaseSettings):
    """Application settings with environment variable support."""
    
    # Database settings
    db_path: Path = Path("ai_mentor.db")
    debug_mode: bool = False
    
    # Ollama/LLM settings
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"
    
    # Application settings
    app_name: str = "AI Mentor Pro"
    version: str = "0.1.0"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Global settings instance
settings = Settings()