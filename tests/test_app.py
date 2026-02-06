"""
Tests for the application module.
Demonstrates testing with mocked secrets.
"""

import os
import pytest
from unittest.mock import patch


class TestSecretValidation:
    """Test secret validation functionality."""
    
    def test_validate_environment_with_all_secrets(self):
        """Test that validation passes when all required secrets are present."""
        env_vars = {
            "DATABASE_URL": "postgresql://test:test@localhost/test",
            "API_KEY": "test_api_key",
            "SECRET_KEY": "test_secret_key_minimum_32_chars_long",
        }
        
        with patch.dict(os.environ, env_vars, clear=False):
            # Import after patching to get fresh module
            from src.app import validate_environment
            # Should not raise
            validate_environment()
    
    def test_validate_environment_missing_secrets(self):
        """Test that validation fails when required secrets are missing."""
        # Clear the required environment variables
        env_vars = {
            "DATABASE_URL": "",
            "API_KEY": "",
            "SECRET_KEY": "",
        }
        
        with patch.dict(os.environ, env_vars, clear=False):
            with pytest.raises(SystemExit):
                from src.app import validate_environment
                # Force reimport
                import importlib
                import src.app
                importlib.reload(src.app)
                src.app.validate_environment()


class TestMaskSecret:
    """Test secret masking functionality."""
    
    def test_mask_secret_normal_length(self):
        """Test masking a normal length secret."""
        from src.app import mask_secret
        
        result = mask_secret("my_secret_api_key_12345")
        assert result.endswith("2345")
        assert result.startswith("*")
        assert "secret" not in result
    
    def test_mask_secret_short_value(self):
        """Test masking a short secret."""
        from src.app import mask_secret
        
        result = mask_secret("abc")
        assert result == "***"
    
    def test_mask_secret_empty_value(self):
        """Test masking an empty secret."""
        from src.app import mask_secret
        
        result = mask_secret("")
        assert result == "***"
    
    def test_mask_secret_custom_visible_chars(self):
        """Test masking with custom visible characters."""
        from src.app import mask_secret
        
        result = mask_secret("my_secret_key", visible_chars=6)
        assert result.endswith("et_key")


class TestDatabaseClient:
    """Test database client secret handling."""
    
    def test_database_client_repr_safe(self):
        """Test that database client repr doesn't expose secrets."""
        env_vars = {
            "DATABASE_URL": "postgresql://user:password@localhost/db",
            "API_KEY": "test_api_key",
            "SECRET_KEY": "test_secret_key_minimum_32_chars_long",
        }
        
        with patch.dict(os.environ, env_vars, clear=False):
            from src.app import DatabaseClient, get_settings
            
            settings = get_settings()
            client = DatabaseClient(settings)
            
            repr_str = repr(client)
            assert "password" not in repr_str
            assert "postgresql" not in repr_str


class TestAPIClient:
    """Test API client secret handling."""
    
    def test_api_client_repr_masked(self):
        """Test that API client repr shows masked key."""
        env_vars = {
            "DATABASE_URL": "postgresql://test:test@localhost/test",
            "API_KEY": "super_secret_api_key_12345",
            "SECRET_KEY": "test_secret_key_minimum_32_chars_long",
        }
        
        with patch.dict(os.environ, env_vars, clear=False):
            from src.app import APIClient, get_settings
            
            # Clear cache to get fresh settings
            get_settings.cache_clear()
            settings = get_settings()
            client = APIClient(settings)
            
            repr_str = repr(client)
            assert "super_secret" not in repr_str
            assert "*" in repr_str


# Fixtures for common test setup
@pytest.fixture
def mock_environment():
    """Provide a mock environment with test secrets."""
    env_vars = {
        "DATABASE_URL": "postgresql://test:test@localhost/test",
        "API_KEY": "test_api_key_12345",
        "SECRET_KEY": "test_secret_key_that_is_long_enough",
        "REDIS_URL": "redis://localhost:6379/0",
        "ENVIRONMENT": "test",
        "DEBUG": "true",
    }
    
    with patch.dict(os.environ, env_vars, clear=False):
        yield env_vars


@pytest.fixture
def clean_settings_cache():
    """Clear the settings cache before and after tests."""
    try:
        from src.app import get_settings
        get_settings.cache_clear()
    except:
        pass
    
    yield
    
    try:
        from src.app import get_settings
        get_settings.cache_clear()
    except:
        pass
