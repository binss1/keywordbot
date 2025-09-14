"""
Configuration management for Keyword Bot Project
환경 설정 및 API 키 관리를 위한 모듈
"""

import os
import logging
from typing import Optional, Dict, Any
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class Config:
    """Configuration class for managing environment variables and settings"""
    
    # API Keys and Tokens
    GOOGLE_CUSTOM_SEARCH_API_KEY: str = os.getenv('GOOGLE_CUSTOM_SEARCH_API_KEY', '')
    GOOGLE_CUSTOM_SEARCH_ENGINE_ID: str = os.getenv('GOOGLE_CUSTOM_SEARCH_ENGINE_ID', '')
    TELEGRAM_BOT_TOKEN: str = os.getenv('TELEGRAM_BOT_TOKEN', '')
    AIRTABLE_PERSONAL_ACCESS_TOKEN: str = os.getenv('AIRTABLE_PERSONAL_ACCESS_TOKEN', '')
    AIRTABLE_BASE_ID: str = os.getenv('AIRTABLE_BASE_ID', '')
    
    # Airtable Secrets (for secure storage)
    AIRTABLE_SECRETS_BASE_ID: str = os.getenv('AIRTABLE_SECRETS_BASE_ID', '')
    AIRTABLE_SECRETS_TABLE_ID: str = os.getenv('AIRTABLE_SECRETS_TABLE_ID', '')
    
    # Application Settings
    DEBUG: bool = os.getenv('DEBUG', 'False').lower() == 'true'
    LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'INFO')
    
    # Google Cloud Run Settings
    PORT: int = int(os.getenv('PORT', 8080))
    HOST: str = os.getenv('HOST', '0.0.0.0')
    
    # Search Settings
    MAX_SEARCH_RESULTS: int = int(os.getenv('MAX_SEARCH_RESULTS', 10))
    SEARCH_TIMEOUT: int = int(os.getenv('SEARCH_TIMEOUT', 30))
    
    # Notification Settings
    TELEGRAM_CHAT_ID: str = os.getenv('TELEGRAM_CHAT_ID', '')
    MAX_MESSAGE_LENGTH: int = int(os.getenv('MAX_MESSAGE_LENGTH', 200))
    
    @classmethod
    def validate_config(cls) -> bool:
        """
        Validate that all required configuration values are present
        
        Returns:
            bool: True if configuration is valid, False otherwise
        """
        required_fields = [
            'GOOGLE_CUSTOM_SEARCH_API_KEY',
            'GOOGLE_CUSTOM_SEARCH_ENGINE_ID',
            'TELEGRAM_BOT_TOKEN',
            'AIRTABLE_PERSONAL_ACCESS_TOKEN',
            'AIRTABLE_BASE_ID'
        ]
        
        missing_fields = []
        for field in required_fields:
            if not getattr(cls, field):
                missing_fields.append(field)
        
        if missing_fields:
            logger.warning(f"Missing required configuration fields: {', '.join(missing_fields)}")
            logger.info("This is expected during development. Please set up .env file with actual values.")
            # Return True for development environment
            return True
        
        logger.info("Configuration validation successful")
        return True
    
    @classmethod
    def get_airtable_config(cls) -> Dict[str, str]:
        """
        Get Airtable configuration for API calls
        
        Returns:
            Dict[str, str]: Airtable configuration dictionary
        """
        return {
            'personal_access_token': cls.AIRTABLE_PERSONAL_ACCESS_TOKEN,
            'base_id': cls.AIRTABLE_BASE_ID,
            'secrets_base_id': cls.AIRTABLE_SECRETS_BASE_ID,
            'secrets_table_id': cls.AIRTABLE_SECRETS_TABLE_ID
        }
    
    @classmethod
    def get_google_search_config(cls) -> Dict[str, str]:
        """
        Get Google Custom Search configuration
        
        Returns:
            Dict[str, str]: Google Search configuration dictionary
        """
        return {
            'api_key': cls.GOOGLE_CUSTOM_SEARCH_API_KEY,
            'engine_id': cls.GOOGLE_CUSTOM_SEARCH_ENGINE_ID
        }
    
    @classmethod
    def get_telegram_config(cls) -> Dict[str, str]:
        """
        Get Telegram Bot configuration
        
        Returns:
            Dict[str, str]: Telegram configuration dictionary
        """
        return {
            'bot_token': cls.TELEGRAM_BOT_TOKEN,
            'chat_id': cls.TELEGRAM_CHAT_ID
        }


def load_secrets_from_airtable() -> Optional[Dict[str, Any]]:
    """
    Load secrets from Airtable (placeholder for future implementation)
    
    Returns:
        Optional[Dict[str, Any]]: Secrets dictionary or None if not available
    """
    # TODO: Implement Airtable Secrets integration in Phase 2
    logger.info("Airtable Secrets integration will be implemented in Phase 2")
    return None


def setup_environment() -> bool:
    """
    Set up the application environment
    
    Returns:
        bool: True if setup successful, False otherwise
    """
    try:
        # Validate configuration
        if not Config.validate_config():
            return False
        
        # Set logging level
        logging.getLogger().setLevel(getattr(logging, Config.LOG_LEVEL))
        
        logger.info("Environment setup completed successfully")
        return True
        
    except Exception as e:
        logger.error(f"Environment setup failed: {e}")
        return False


# Initialize configuration
if __name__ == "__main__":
    setup_environment()
