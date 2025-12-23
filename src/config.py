"""Configuration management for the application"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Application configuration"""

    # Riot API Settings
    RIOT_API_KEY = os.getenv("RIOT_API_KEY")
    REGION = os.getenv("REGION", "euw1")
    PLATFORM = os.getenv("PLATFORM", "europe")

    # Data storage
    DATA_DIR = Path(os.getenv("DATA_DIR", "data"))

    # API Rate limiting (adjust based on your API key type)
    # Development key: 20 requests per second, 100 requests per 2 minutes
    RATE_LIMIT_SECONDS = 20
    RATE_LIMIT_MINUTES = 100

    @classmethod
    def validate(cls):
        """Validate that required configuration is present"""
        if not cls.RIOT_API_KEY or cls.RIOT_API_KEY == "your_riot_api_key_here":
            raise ValueError(
                "RIOT_API_KEY not set. Please add your API key to the .env file"
            )

        # Create data directory if it doesn't exist
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)
