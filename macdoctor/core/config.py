"""Configuration management for MacDoctor"""

import os
from pathlib import Path
from typing import Optional


class Config:
    """Application configuration"""
    
    # Directories
    BASE_DIR = Path.home() / ".macdoctor"
    INCIDENTS_DIR = BASE_DIR / "incidents"
    DEBUG_DIR = BASE_DIR / "debug"
    
    # OpenAI
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL = os.getenv("MACDOCTOR_OPENAI_MODEL", "gpt-4-turbo-preview")  # Can override with env var
    
    # Log collection defaults
    DEFAULT_TIME_WINDOW_MINUTES = 20
    MAX_LOG_LINES = 350
    MAX_PATTERN_SAMPLES = 3
    
    # Safety
    ALLOW_LOW_RISK = True
    ALLOW_MEDIUM_RISK = True
    ALLOW_HIGH_RISK = False  # Blocked in v1
    
    @classmethod
    def ensure_directories(cls):
        """Create necessary directories if they don't exist"""
        cls.BASE_DIR.mkdir(exist_ok=True)
        cls.INCIDENTS_DIR.mkdir(exist_ok=True)
        cls.DEBUG_DIR.mkdir(exist_ok=True)
    
    @classmethod
    def validate(cls, require_openai: bool = True) -> bool:
        """Validate configuration"""
        if require_openai and not cls.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY environment variable not set")
        cls.ensure_directories()
        return True

