"""
Configuration management for Slack Summary Streamer.
Loads environment variables and provides application settings.
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Application configuration."""

    # API Keys
    COHERE_API_KEY = os.getenv("COHERE_API_KEY")
    SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN")
    SLACK_ACCESS_TOKEN = os.getenv("SLACK_ACCESS_TOKEN")
    SLACK_REFRESH_TOKEN = os.getenv("SLACK_REFRESH_TOKEN")

    # Database
    DATABASE_PATH = os.path.join("data", "summaries.db")

    # Cohere Settings
    COHERE_MODEL = "command-r7b-12-2024"  # Current available model (Dec 2024 release)
    COHERE_TEMPERATURE = 0.3
    COHERE_MAX_TOKENS = 500

    # Slack Settings
    MAX_MESSAGES_PER_FETCH = 1000

    # Chunking Settings (for Map-Reduce)
    CHUNK_SIZE = 50  # Number of messages per chunk
    CHUNK_OVERLAP = 5

    # Scheduler Settings
    DEFAULT_REFRESH_INTERVAL = 3  # Hours
    AVAILABLE_INTERVALS = [1, 2, 3, 6, 12, 24]  # Hours

    # Smart Actions Settings
    ACTION_RECOMMENDATIONS_ENABLED = True
    SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")  # Optional: For music API integration
    SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")  # Optional
    OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")  # Optional: For weather-based food suggestions

    @classmethod
    def validate(cls):
        """Validate required configuration."""
        errors = []

        if not cls.COHERE_API_KEY:
            errors.append("COHERE_API_KEY is not set in .env file")

        if not cls.SLACK_BOT_TOKEN and not cls.SLACK_ACCESS_TOKEN:
            errors.append("Neither SLACK_BOT_TOKEN nor SLACK_ACCESS_TOKEN is set in .env file")

        return errors


# Validate configuration on import
config_errors = Config.validate()
if config_errors:
    print("Warning: Configuration issues detected:")
    for error in config_errors:
        print(f"  - {error}")
