# Azure Key Vault Integration

This document explains how to integrate Azure Key Vault with GitHub Actions for secret management.

## Overview

Azure Key Vault provides a secure, centralized store for secrets, keys, and certificates. When combined with GitHub Actions, you get:

- **Centralized secret management** - One source of truth for secrets
- **Audit logging** - Track who accessed which secrets
- **Automatic rotation** - Rotate secrets without updating GitHub
- **Fine-grained access control** - RBAC for secret access

## Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  GitHub Actions │────▶│  Azure Key Vault │────▶│   Application   │
│    Workflow     │     │                  │     │                 │
└─────────────────┘     └──────────────────┘     └─────────────────┘
        │                        │
        │ Authenticate via       │ Secrets stored
        │ - Service Principal    │ - DatabaseConnectionString
        │ - OIDC Federation      │ - ApiKey
        │ - Managed Identity     │ - EncryptionKey
        │                        │
        ▼                        ▼
┌─────────────────┐     ┌──────────────────┐
│ GitHub Secrets  │     │   Access Policy  │
│ (Azure creds)   │     │   or RBAC        │
└─────────────────┘     └──────────────────┘
```

## Setup Guide

### 1. Create Azure Key Vault

```bash
# Login to Azure
az login

# Create resource group
az group create \
  --name myapp-rg \
  --location eastus

# Create Key Vault
az keyvault create \
  --name myapp-keyvault-prod \
  --resource-group myapp-rg \
  --location eastus \
  --sku standard

# Add secrets
az keyvault secret set \
  --vault-name myapp-keyvault-prod \
  --name "DatabaseConnectionString" \
  --value "postgresql://user:pass@host:5432/db"

az keyvault secret set \
  --vault-name myapp-keyvault-prod \
  --name "ApiKey" \
  --value "your-api-key-here"

az keyvault secret set \
  --vault-name myapp-keyvault-prod \
  --name "EncryptionKey" \
  --value "your-32-char-encryption-key"
```

### 2. Create Service Principal

```bash
# Create service principal with Key Vault access
az ad sp create-for-rbac \
  --name "github-actions-myapp" \
  --role "Key Vault Secrets User" \
  --scopes /subscriptions/{subscription-id}/resourceGroups/myapp-rg/providers/Microsoft.KeyVault/vaults/myapp-keyvault-prod \
  --json-auth
```

Save the output - you'll add it as a GitHub Secret.

### 3. Configure GitHub Secrets

Add these secrets to your repository:

| Secret Name | Value |
|-------------|-------|
| `AZURE_CREDENTIALS` | Full JSON output from service principal creation |
| `AZURE_CLIENT_ID` | For OIDC authentication |
| `AZURE_TENANT_ID` | For OIDC authentication |
| `AZURE_SUBSCRIPTION_ID` | For OIDC authentication |

Add this variable:

| Variable Name | Value |
|---------------|-------|
| `AZURE_KEYVAULT_NAME` | `myapp-keyvault-prod` |

### 4. (Recommended) Configure OIDC Federation

OIDC is more secure than storing service principal credentials:

```bash
# Create federated credential for GitHub Actions
az ad app federated-credential create \
  --id {app-object-id} \
  --parameters '{
    "name": "github-main",
    "issuer": "https://token.actions.githubusercontent.com",
    "subject": "repo:your-org/your-repo:ref:refs/heads/main",
    "audiences": ["api://AzureADTokenExchange"]
  }'
```

## Workflow Examples

### Basic Usage

```yaml
- name: Azure Login
  uses: azure/login@v2
  with:
    creds: ${{ secrets.AZURE_CREDENTIALS }}

- name: Get secrets from Key Vault
  uses: azure/get-keyvault-secrets@v1
  with:
    keyvault: ${{ vars.AZURE_KEYVAULT_NAME }}
    secrets: 'DatabaseConnectionString, ApiKey'
  id: keyvault

- name: Use secrets
  env:
    DATABASE_URL: ${{ steps.keyvault.outputs.DatabaseConnectionString }}
    API_KEY: ${{ steps.keyvault.outputs.ApiKey }}
  run: ./deploy.sh
```

### With OIDC (Recommended)

```yaml
permissions:
  id-token: write
  contents: read

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - name: Azure Login with OIDC
        uses: azure/login@v2
        with:
          client-id: ${{ secrets.AZURE_CLIENT_ID }}
          tenant-id: ${{ secrets.AZURE_TENANT_ID }}
          subscription-id: ${{ secrets.AZURE_SUBSCRIPTION_ID }}
```

## Python Integration

Install the Azure SDK:

```bash
pip install azure-identity azure-keyvault-secrets
```

Use the provided module:

```python
from src.azure_keyvault import KeyVaultSettings

# Initialize settings (uses AZURE_KEYVAULT_NAME env var)
settings = KeyVaultSettings()

# Access secrets
db_url = settings.database_url
api_key = settings.api_key
```

## Security Best Practices

1. **Use OIDC over service principals** - No long-lived credentials
2. **Enable Key Vault logging** - Monitor secret access
3. **Use separate vaults per environment** - Isolation between dev/prod
4. **Enable soft delete** - Recover accidentally deleted secrets
5. **Rotate secrets regularly** - Update secrets without changing code

## Troubleshooting

### "Access denied" errors

Ensure the service principal has the "Key Vault Secrets User" role:

```bash
az role assignment create \
  --role "Key Vault Secrets User" \
  --assignee {service-principal-id} \
  --scope /subscriptions/{sub}/resourceGroups/{rg}/providers/Microsoft.KeyVault/vaults/{vault}
```

### Secret not found

Check the secret exists:

```bash
az keyvault secret list --vault-name myapp-keyvault-prod
```

### OIDC token errors

Ensure the federated credential subject matches your workflow:

- For branches: `repo:org/repo:ref:refs/heads/main`
- For environments: `repo:org/repo:environment:production`
- For pull requests: `repo:org/repo:pull_request`
