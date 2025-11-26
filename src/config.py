"""Configuration management for Personal GMass"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Configuration settings"""
    
    # SMTP Settings
    SMTP_SERVER = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
    SMTP_PORT = int(os.getenv('SMTP_PORT', 587))
    
    # Email Credentials
    EMAIL_ADDRESS = os.getenv('')
    EMAIL_PASSWORD = os.getenv('')
    
    # Sender Info
    SENDER_NAME = os.getenv('Wilfredo', 'Personal GMass')
    
    # Default Settings
    DEFAULT_DELAY = int(os.getenv('DEFAULT_DELAY', 2))
    MAX_RETRIES = int(os.getenv('MAX_RETRIES', 3))
    
    # Directories
    PROJECT_ROOT = Path(__file__).parent.parent
    TEMPLATES_DIR = PROJECT_ROOT / 'templates'
    LISTS_DIR = PROJECT_ROOT / 'lists'
    LOGS_DIR = PROJECT_ROOT / 'logs'
    
    def __init__(self):
        """Initialize configuration and create directories"""
        self.TEMPLATES_DIR.mkdir(exist_ok=True)
        self.LISTS_DIR.mkdir(exist_ok=True)
        self.LOGS_DIR.mkdir(exist_ok=True)
    
    def validate(self):
        """Validate configuration"""
        if not self.EMAIL_ADDRESS:
            raise ValueError("EMAIL_ADDRESS not set in environment")
        if not self.EMAIL_PASSWORD:
            raise ValueError("EMAIL_PASSWORD not set in environment")
        
        return True

# Global config instance
config = Config()
