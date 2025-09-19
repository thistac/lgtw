"""
Manages application settings and configuration loading.

This module uses pydantic-settings to load configuration from environment
variables and .env files, providing a centralized and validated source of truth
for all configuration parameters.
"""
from pydantic_settings import BaseSettings
from pydantic import model_validator

class Settings(BaseSettings):
    """
    Defines the application's configuration settings.
    
    Attributes are loaded from an .env file and validated upon instantiation.
    """
    # Core settings
    ENCRYPTION_KEY: str | None = None # Key for encrypting/decrypting credentials
    DATABASE_URL: str | None = None   # Full database connection string

    # Logging configuration
    LOG_LEVEL: str = "INFO"           # Logging level (e.g., DEBUG, INFO, WARNING, ERROR)

    # Database components for dynamic URL assembly
    DATABASE_USER: str | None = None  # PostgreSQL username
    DATABASE_PASS: str | None = None  # PostgreSQL password
    DATABASE_HOST: str | None = None  # PostgreSQL host
    DATABASE_PORT: int | None = None  # PostgreSQL port
    DATABASE_NAME: str | None = None  # PostgreSQL database name

    class Config:
        env_file = "../.env"

    @model_validator(mode='after')
    def validate_settings(self) -> 'Settings':
        """
        Assembles DATABASE_URL from its components if it's not provided directly.
        Also validates that essential settings are present after loading.
        """
        # Assemble DB URL if components are provided
        if not self.DATABASE_URL and all([self.DATABASE_USER, self.DATABASE_PASS, self.DATABASE_HOST, self.DATABASE_PORT, self.DATABASE_NAME]):
            self.DATABASE_URL = f"postgresql://{self.DATABASE_USER}:{self.DATABASE_PASS}@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"
        
        # Ensure essential settings are loaded
        if not self.DATABASE_URL:
            raise ValueError("DATABASE_URL must be set either directly or via its components.")
        
        if not self.ENCRYPTION_KEY:
            raise ValueError("ENCRYPTION_KEY must be set.")
        
        return self

settings = Settings()
