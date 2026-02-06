"""
Azure Key Vault Integration Module

This module demonstrates how to read secrets from Azure Key Vault
in a Python application. Secrets can be fetched at runtime instead
of being passed as environment variables.

Prerequisites:
    pip install azure-identity azure-keyvault-secrets
"""

import os
import logging
from typing import Optional
from functools import lru_cache

logger = logging.getLogger(__name__)


class AzureKeyVaultClient:
    """
    Client for fetching secrets from Azure Key Vault.
    
    Authentication methods (in order of precedence):
    1. Environment variables (AZURE_CLIENT_ID, AZURE_CLIENT_SECRET, AZURE_TENANT_ID)
    2. Managed Identity (when running in Azure)
    3. Azure CLI credentials (for local development)
    4. Visual Studio Code credentials
    """
    
    def __init__(self, vault_name: Optional[str] = None):
        """
        Initialize the Key Vault client.
        
        Args:
            vault_name: Name of the Azure Key Vault (without .vault.azure.net)
                       If not provided, reads from AZURE_KEYVAULT_NAME env var
        """
        self.vault_name = vault_name or os.getenv("AZURE_KEYVAULT_NAME")
        
        if not self.vault_name:
            raise ValueError(
                "Key Vault name must be provided either as argument "
                "or via AZURE_KEYVAULT_NAME environment variable"
            )
        
        self.vault_url = f"https://{self.vault_name}.vault.azure.net"
        self._client = None
    
    @property
    def client(self):
        """Lazy initialization of the SecretClient."""
        if self._client is None:
            try:
                from azure.identity import DefaultAzureCredential
                from azure.keyvault.secrets import SecretClient
                
                # DefaultAzureCredential tries multiple auth methods automatically
                credential = DefaultAzureCredential()
                self._client = SecretClient(
                    vault_url=self.vault_url,
                    credential=credential
                )
                logger.info(f"Connected to Azure Key Vault: {self.vault_name}")
            except ImportError:
                raise ImportError(
                    "Azure SDK not installed. Run: "
                    "pip install azure-identity azure-keyvault-secrets"
                )
        return self._client
    
    def get_secret(self, secret_name: str) -> str:
        """
        Retrieve a secret from Azure Key Vault.
        
        Args:
            secret_name: Name of the secret in Key Vault
            
        Returns:
            The secret value as a string
            
        Raises:
            azure.core.exceptions.ResourceNotFoundError: If secret doesn't exist
        """
        try:
            secret = self.client.get_secret(secret_name)
            logger.debug(f"Successfully retrieved secret: {secret_name}")
            return secret.value
        except Exception as e:
            logger.error(f"Failed to retrieve secret '{secret_name}': {e}")
            raise
    
    def get_secret_with_fallback(
        self, 
        secret_name: str, 
        env_var: Optional[str] = None,
        default: Optional[str] = None
    ) -> Optional[str]:
        """
        Get secret from Key Vault with fallback to environment variable.
        
        This is useful for local development where you might use env vars
        but production uses Key Vault.
        
        Args:
            secret_name: Name of the secret in Key Vault
            env_var: Environment variable name to check as fallback
            default: Default value if neither source has the secret
            
        Returns:
            The secret value or default
        """
        # First, try environment variable (for local dev or GitHub Actions)
        if env_var:
            env_value = os.getenv(env_var)
            if env_value:
                logger.debug(f"Using {env_var} from environment")
                return env_value
        
        # Then try Key Vault
        try:
            return self.get_secret(secret_name)
        except Exception as e:
            logger.warning(f"Could not fetch from Key Vault: {e}")
            if default is not None:
                logger.debug(f"Using default value for {secret_name}")
                return default
            raise
    
    def list_secrets(self) -> list:
        """List all secret names in the Key Vault (not values)."""
        secrets = []
        for secret_properties in self.client.list_properties_of_secrets():
            secrets.append({
                "name": secret_properties.name,
                "enabled": secret_properties.enabled,
                "created_on": secret_properties.created_on,
                "updated_on": secret_properties.updated_on,
            })
        return secrets


# Cached instance for reuse
@lru_cache()
def get_keyvault_client(vault_name: Optional[str] = None) -> AzureKeyVaultClient:
    """Get a cached Key Vault client instance."""
    return AzureKeyVaultClient(vault_name)


class KeyVaultSettings:
    """
    Application settings that can load from Azure Key Vault.
    
    This class demonstrates a hybrid approach where secrets can come from
    either environment variables (set by GitHub Actions) or directly from
    Azure Key Vault at runtime.
    """
    
    def __init__(self, use_keyvault: bool = True):
        """
        Initialize settings.
        
        Args:
            use_keyvault: If True, attempt to fetch secrets from Key Vault.
                         If False, only use environment variables.
        """
        self.use_keyvault = use_keyvault and os.getenv("AZURE_KEYVAULT_NAME")
        self._keyvault = None
        
        if self.use_keyvault:
            try:
                self._keyvault = get_keyvault_client()
            except Exception as e:
                logger.warning(f"Key Vault not available: {e}")
                self.use_keyvault = False
    
    def _get_value(
        self, 
        keyvault_name: str, 
        env_name: str, 
        required: bool = True
    ) -> Optional[str]:
        """Get a configuration value from Key Vault or environment."""
        # Try environment first (GitHub Actions sets these)
        value = os.getenv(env_name)
        if value:
            return value
        
        # Try Key Vault
        if self.use_keyvault and self._keyvault:
            try:
                return self._keyvault.get_secret(keyvault_name)
            except Exception:
                pass
        
        if required:
            raise ValueError(
                f"Required secret '{env_name}' not found in environment "
                f"or Key Vault ('{keyvault_name}')"
            )
        return None
    
    @property
    def database_url(self) -> str:
        """Database connection string."""
        return self._get_value("DatabaseConnectionString", "DATABASE_URL")
    
    @property
    def api_key(self) -> str:
        """External API key."""
        return self._get_value("ApiKey", "API_KEY")
    
    @property
    def secret_key(self) -> str:
        """Application secret key."""
        return self._get_value("EncryptionKey", "SECRET_KEY")
    
    @property
    def redis_url(self) -> Optional[str]:
        """Redis connection URL (optional)."""
        return self._get_value("RedisConnectionString", "REDIS_URL", required=False)


# ============================================================
# Example usage
# ============================================================

def demo_keyvault_usage():
    """Demonstrate Azure Key Vault usage patterns."""
    
    print("=" * 60)
    print("Azure Key Vault Demo")
    print("=" * 60)
    
    # Check if Key Vault is configured
    vault_name = os.getenv("AZURE_KEYVAULT_NAME")
    if not vault_name:
        print("\n⚠️  AZURE_KEYVAULT_NAME not set")
        print("   Set this environment variable to enable Key Vault integration")
        print("\n   Example:")
        print("   export AZURE_KEYVAULT_NAME=myapp-keyvault-prod")
        return
    
    print(f"\n📦 Key Vault: {vault_name}")
    
    try:
        # Initialize the client
        client = get_keyvault_client(vault_name)
        
        # List available secrets (names only, not values)
        print("\n📋 Available secrets:")
        for secret in client.list_secrets():
            status = "✅" if secret["enabled"] else "❌"
            print(f"   {status} {secret['name']}")
        
        # Fetch a specific secret
        print("\n🔐 Fetching secrets...")
        
        # Method 1: Direct fetch
        try:
            db_url = client.get_secret("DatabaseConnectionString")
            print(f"   DATABASE_URL: {'*' * 20}...{db_url[-4:]}")
        except Exception as e:
            print(f"   DATABASE_URL: Not found ({e})")
        
        # Method 2: With fallback to environment variable
        api_key = client.get_secret_with_fallback(
            secret_name="ApiKey",
            env_var="API_KEY",
            default="default-dev-key"
        )
        print(f"   API_KEY: {'*' * 16}...{api_key[-4:] if api_key else 'N/A'}")
        
    except ImportError as e:
        print(f"\n❌ Azure SDK not installed: {e}")
        print("   Run: pip install azure-identity azure-keyvault-secrets")
    except Exception as e:
        print(f"\n❌ Error connecting to Key Vault: {e}")
        print("   Ensure you're authenticated via Azure CLI or have proper credentials")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    demo_keyvault_usage()
