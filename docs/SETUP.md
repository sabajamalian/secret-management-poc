# GitHub Secrets Setup Guide

This guide explains how to configure GitHub Secrets for your repository to enable secure secret management across environments.

## Table of Contents

1. [Understanding GitHub Secrets](#understanding-github-secrets)
2. [Setting Up Repository Secrets](#setting-up-repository-secrets)
3. [Creating Environments](#creating-environments)
4. [Configuring Environment Secrets](#configuring-environment-secrets)
5. [Protection Rules](#protection-rules)
6. [Using Secrets in Workflows](#using-secrets-in-workflows)
7. [Best Practices](#best-practices)
8. [Troubleshooting](#troubleshooting)

---

## Understanding GitHub Secrets

### Types of Secrets

| Type | Scope | Access | Use Case |
|------|-------|--------|----------|
| **Repository Secrets** | Single repo | All workflows | CI tokens, test API keys |
| **Environment Secrets** | Specific environment | Workflows using that environment | Database credentials, production keys |
| **Organization Secrets** | Multiple repos | Selected repositories | Shared service accounts |

### Secret Properties

- ✅ Encrypted at rest using libsodium sealed box
- ✅ Masked in workflow logs (replaced with `***`)
- ✅ Not exposed in pull requests from forks
- ✅ Limited to 48KB per secret
- ❌ Cannot be viewed after creation (only updated/deleted)

---

## Setting Up Repository Secrets

### Via GitHub UI

1. Navigate to your repository
2. Go to **Settings** → **Secrets and variables** → **Actions**
3. Click **New repository secret**
4. Enter the secret name and value
5. Click **Add secret**

### Via GitHub CLI

```bash
# Install GitHub CLI if needed
brew install gh

# Authenticate
gh auth login

# Add a repository secret
gh secret set SECRET_NAME --body "secret_value"

# Add a secret from a file
gh secret set SECRET_NAME < secret_file.txt

# Add a secret interactively (for sensitive values)
gh secret set SECRET_NAME
```

### Via API

```bash
# First, get the repository public key
curl -X GET \
  -H "Authorization: Bearer $GITHUB_TOKEN" \
  "https://api.github.com/repos/OWNER/REPO/actions/secrets/public-key"

# Then create the secret (value must be encrypted with the public key)
curl -X PUT \
  -H "Authorization: Bearer $GITHUB_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"encrypted_value":"ENCRYPTED_VALUE","key_id":"KEY_ID"}' \
  "https://api.github.com/repos/OWNER/REPO/actions/secrets/SECRET_NAME"
```

---

## Creating Environments

### Via GitHub UI

1. Go to **Settings** → **Environments**
2. Click **New environment**
3. Enter environment name (e.g., `development`, `staging`, `production`)
4. Click **Configure environment**

### Recommended Environment Structure

```
├── development     # Auto-deploy on develop branch
├── staging         # Auto-deploy on main branch  
└── production      # Manual deploy with approvals
```

---

## Configuring Environment Secrets

### Adding Secrets to an Environment

1. Go to **Settings** → **Environments** → Select environment
2. Under **Environment secrets**, click **Add secret**
3. Enter the secret name and value
4. Click **Add secret**

### Example: Setting Up Production Secrets

```bash
# Using GitHub CLI with environment flag
gh secret set DATABASE_URL --env production
gh secret set API_KEY --env production
gh secret set AWS_ACCESS_KEY_ID --env production
gh secret set AWS_SECRET_ACCESS_KEY --env production
```

### Environment Variables vs Secrets

| Use Secrets For | Use Variables For |
|-----------------|-------------------|
| Passwords | Region names |
| API keys | Feature flags |
| Connection strings | Non-sensitive config |
| Private keys | Version numbers |

---

## Protection Rules

### Available Protection Rules

| Rule | Description | Recommended For |
|------|-------------|-----------------|
| **Required reviewers** | Specific users must approve | Production |
| **Wait timer** | Delay before deployment | Production |
| **Deployment branches** | Limit which branches can deploy | All |
| **Custom rules** | GitHub Apps can control | Enterprise |

### Configuring Production Protection

1. Go to **Settings** → **Environments** → **production**
2. Enable **Required reviewers**
   - Add team leads or senior developers
   - Consider requiring multiple approvals
3. Enable **Wait timer** (optional)
   - Set 5-15 minutes for production
   - Gives time to cancel if issues are spotted
4. Configure **Deployment branches**
   - Select "Protected branches" or specific branches
   - Typically only `main` for production

### Example Protection Configuration

```yaml
# production environment settings
Required reviewers: 
  - @team-lead
  - @senior-dev
Wait timer: 10 minutes
Deployment branches: 
  - main
```

---

## Using Secrets in Workflows

### Basic Usage

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - name: Use secret
        env:
          API_KEY: ${{ secrets.API_KEY }}
        run: |
          # Secret is available as environment variable
          ./deploy.sh
```

### With Environments

```yaml
jobs:
  deploy-production:
    runs-on: ubuntu-latest
    environment: production  # Enables environment secrets
    steps:
      - name: Deploy
        env:
          # These secrets come from the 'production' environment
          DATABASE_URL: ${{ secrets.DATABASE_URL }}
          API_KEY: ${{ secrets.API_KEY }}
        run: |
          ./scripts/deploy.sh production
```

### Conditional Secrets

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: ${{ github.ref == 'refs/heads/main' && 'production' || 'staging' }}
    steps:
      - name: Deploy
        env:
          # Uses production or staging secrets based on branch
          DATABASE_URL: ${{ secrets.DATABASE_URL }}
        run: ./deploy.sh
```

### Using Secrets in Docker Build

```yaml
- name: Build and push
  uses: docker/build-push-action@v5
  with:
    context: .
    push: true
    tags: myapp:latest
    build-args: |
      API_KEY=${{ secrets.API_KEY }}
    secrets: |
      "db_url=${{ secrets.DATABASE_URL }}"
```

---

## Best Practices

### ✅ Do

1. **Use environment-specific secrets**
   - Different credentials for dev/staging/prod
   - Isolate blast radius of compromised secrets

2. **Rotate secrets regularly**
   - Set calendar reminders
   - Use automation where possible

3. **Use least privilege**
   - Create service accounts with minimal permissions
   - Use role-based access in cloud providers

4. **Audit secret usage**
   - Review GitHub audit logs
   - Monitor for unauthorized access

5. **Use protection rules for production**
   - Require approvals
   - Limit deployment branches

### ❌ Don't

1. **Never log secrets**
   ```bash
   # BAD - secret will be exposed
   echo $DATABASE_URL
   
   # GOOD - masked output
   echo "Database configured: $(echo $DATABASE_URL | cut -c1-10)..."
   ```

2. **Never commit secrets**
   ```gitignore
   # .gitignore
   .env
   .env.local
   *.pem
   *.key
   ```

3. **Don't use the same secrets across environments**

4. **Don't share secrets via chat/email**
   - Use GitHub Secrets or a secrets manager

---

## Troubleshooting

### Secret Not Available

**Problem:** Secret shows as empty in workflow

**Solutions:**
1. Check secret name matches exactly (case-sensitive)
2. Verify secret is set at correct level (repo vs environment)
3. Ensure workflow specifies `environment:` for environment secrets
4. Check if running from a fork (secrets not available)

### Secret Masked Incorrectly

**Problem:** Partial secret values appearing in logs

**Solutions:**
1. Avoid short secrets (< 4 characters won't be masked)
2. Don't echo secrets directly
3. Use base64 encoding for complex values

### Environment Not Triggering

**Problem:** Environment protection not enforced

**Solutions:**
1. Verify `environment:` is specified in job
2. Check deployment branch rules match
3. Ensure required reviewers are set correctly

### Debugging Secrets

```yaml
# Safe way to verify a secret is set (don't print value!)
- name: Verify secrets
  run: |
    if [ -n "${{ secrets.API_KEY }}" ]; then
      echo "✅ API_KEY is set"
    else
      echo "❌ API_KEY is not set"
      exit 1
    fi
```

---

## Additional Resources

- [GitHub Docs: Encrypted Secrets](https://docs.github.com/en/actions/security-guides/encrypted-secrets)
- [GitHub Docs: Environments](https://docs.github.com/en/actions/deployment/targeting-different-environments/using-environments-for-deployment)
- [GitHub Security Best Practices](https://docs.github.com/en/actions/security-guides/security-hardening-for-github-actions)
