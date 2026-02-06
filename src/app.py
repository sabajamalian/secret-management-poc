"""
Sample Application Demonstrating Secret Management Best Practices

This module shows how to properly load and use secrets from environment variables,
which are populated by GitHub Actions from GitHub Secrets.
"""

import os
import sys
from functools import lru_cache
from typing import Optional

# Use pydantic for validated settings (recommended)
try:
    from pydantic_settings import BaseSettings
    from pydantic import Field, SecretStr
    PYDANTIC_AVAILABLE = True
except ImportError:
    PYDANTIC_AVAILABLE = False


if PYDANTIC_AVAILABLE:
    class Settings(BaseSettings):
        """
        Application settings loaded from environment variables.
        
        In production, these are populated by GitHub Actions from GitHub Secrets.
        Locally, they can be loaded from a .env file.
        """
        
        # Environment
        environment: str = Field(default="development", description="Current environment")
        debug: bool = Field(default=False, description="Debug mode")
        
        # Database - Using SecretStr to prevent accidental logging
        database_url: SecretStr = Field(..., description="Database connection string")
        database_pool_size: int = Field(default=5, description="Database connection pool size")
        
        # Redis
        redis_url: Optional[SecretStr] = Field(default=None, description="Redis connection URL")
        
        # API Keys - SecretStr prevents values from being printed
        api_key: SecretStr = Field(..., description="External API key")
        secret_key: SecretStr = Field(..., description="Application secret key")
        
        # AWS (optional - may use IAM roles instead)
        aws_access_key_id: Optional[str] = Field(default=None)
        aws_secret_access_key: Optional[SecretStr] = Field(default=None)
        aws_region: str = Field(default="us-east-1")
        
        # External Services
        sentry_dsn: Optional[str] = Field(default=None, description="Sentry DSN for error tracking")
        stripe_secret_key: Optional[SecretStr] = Field(default=None)
        
        class Config:
            env_file = ".env"
            env_file_encoding = "utf-8"
            case_sensitive = False
    
    @lru_cache()
    def get_settings() -> Settings:
        """
        Get cached settings instance.
        Uses lru_cache to ensure settings are only loaded once.
        """
        return Settings()

else:
    # Fallback for environments without pydantic
    class SimpleSettings:
        """Simple settings loader without pydantic validation."""
        
        def __init__(self):
            self.environment = os.getenv("ENVIRONMENT", "development")
            self.debug = os.getenv("DEBUG", "false").lower() == "true"
            self.database_url = os.environ["DATABASE_URL"]  # Required
            self.api_key = os.environ["API_KEY"]  # Required
            self.secret_key = os.environ["SECRET_KEY"]  # Required
            self.redis_url = os.getenv("REDIS_URL")
            self.sentry_dsn = os.getenv("SENTRY_DSN")
        
        def __repr__(self):
            # Never print sensitive values
            return f"<Settings environment={self.environment}>"
    
    _settings = None
    
    def get_settings():
        global _settings
        if _settings is None:
            _settings = SimpleSettings()
        return _settings


def mask_secret(value: str, visible_chars: int = 4) -> str:
    """
    Mask a secret value for safe logging.
    Shows only the last few characters.
    """
    if not value or len(value) <= visible_chars:
        return "***"
    return "*" * (len(value) - visible_chars) + value[-visible_chars:]


def validate_environment():
    """
    Validate that all required secrets are present.
    Call this at application startup.
    """
    required_vars = [
        "DATABASE_URL",
        "API_KEY", 
        "SECRET_KEY",
    ]
    
    missing = [var for var in required_vars if not os.getenv(var)]
    
    if missing:
        print(f"❌ Missing required environment variables: {', '.join(missing)}")
        print("   These should be configured as GitHub Secrets and passed to the workflow.")
        sys.exit(1)
    
    print("✅ All required secrets are configured")
    
    # Log which optional secrets are configured (without values)
    optional_vars = ["REDIS_URL", "SENTRY_DSN", "STRIPE_SECRET_KEY"]
    configured = [var for var in optional_vars if os.getenv(var)]
    if configured:
        print(f"ℹ️  Optional secrets configured: {', '.join(configured)}")


def init_app():
    """
    Initialize application with secrets.
    Demonstrates proper secret handling.
    """
    validate_environment()
    
    settings = get_settings()
    
    # Safe logging - never log actual secret values
    print(f"🚀 Starting application in {settings.environment} mode")
    print(f"   Debug: {settings.debug}")
    
    # Initialize database connection
    # db_url = settings.database_url.get_secret_value() if PYDANTIC_AVAILABLE else settings.database_url
    # database.connect(db_url)
    
    # Initialize error tracking
    if settings.sentry_dsn:
        # import sentry_sdk
        # sentry_sdk.init(dsn=settings.sentry_dsn, environment=settings.environment)
        print("   Sentry: Configured")
    
    return settings


# Example of using secrets in different contexts
class DatabaseClient:
    """Example database client that uses secrets properly."""
    
    def __init__(self, settings):
        # Get the actual secret value only when needed
        if PYDANTIC_AVAILABLE:
            self._connection_string = settings.database_url.get_secret_value()
        else:
            self._connection_string = settings.database_url
    
    def __repr__(self):
        # Never expose connection string in repr
        return "<DatabaseClient connected=True>"


class APIClient:
    """Example API client demonstrating secret usage."""
    
    def __init__(self, settings):
        if PYDANTIC_AVAILABLE:
            self._api_key = settings.api_key.get_secret_value()
        else:
            self._api_key = settings.api_key
    
    def _get_headers(self):
        """Generate headers with API key."""
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json"
        }
    
    def __repr__(self):
        # Safe repr - don't expose API key
        return f"<APIClient key={mask_secret(self._api_key)}>"


if __name__ == "__main__":
    # Example usage
    settings = init_app()
    
    # Create clients
    db = DatabaseClient(settings)
    api = APIClient(settings)
    
    print(f"\nClients initialized:")
    print(f"  Database: {db}")
    print(f"  API: {api}")
