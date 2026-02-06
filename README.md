# GitHub Secret Management Demo

This repository demonstrates how to use GitHub's built-in secret management features to securely handle sensitive configuration across multiple environments.

## 🔐 Overview

GitHub provides three levels of secret management:

| Level | Scope | Use Case |
|-------|-------|----------|
| **Repository Secrets** | Single repository | API keys, tokens specific to one project |
| **Environment Secrets** | Specific environment (dev/staging/prod) | Environment-specific credentials |
| **Organization Secrets** | All/selected repositories | Shared credentials across projects |

## 📁 Repository Structure

```
.
├── .github/
│   └── workflows/
│       ├── deploy-dev.yml        # Development deployment
│       ├── deploy-staging.yml    # Staging deployment
│       ├── deploy-prod.yml       # Production deployment
│       └── ci.yml                # Continuous integration
├── config/
│   ├── dev.env.example           # Dev environment template
│   ├── staging.env.example       # Staging environment template
│   └── prod.env.example          # Production environment template
├── src/
│   └── app.py                    # Sample application
├── scripts/
│   └── deploy.sh                 # Deployment script
└── docs/
    └── SETUP.md                  # Setup instructions
```

## 🚀 Quick Start

### 1. Configure GitHub Environments

Navigate to **Settings → Environments** in your repository and create:
- `development`
- `staging`
- `production`

### 2. Add Environment Secrets

For each environment, add the required secrets:

| Secret Name | Description |
|-------------|-------------|
| `DATABASE_URL` | Database connection string |
| `API_KEY` | External API key |
| `AWS_ACCESS_KEY_ID` | AWS credentials |
| `AWS_SECRET_ACCESS_KEY` | AWS credentials |

### 3. Configure Protection Rules

For production environment, enable:
- ✅ Required reviewers
- ✅ Wait timer (optional)
- ✅ Deployment branches (e.g., `main` only)

## 🔒 Security Best Practices

1. **Never commit secrets** - Use `.gitignore` for local env files
2. **Rotate secrets regularly** - Update secrets periodically
3. **Use environment protection** - Require approvals for production
4. **Principle of least privilege** - Only grant necessary access
5. **Audit secret usage** - Review GitHub audit logs

## 📖 Documentation

- [Setup Guide](docs/SETUP.md)
- [GitHub Secrets Documentation](https://docs.github.com/en/actions/security-guides/encrypted-secrets)
- [GitHub Environments](https://docs.github.com/en/actions/deployment/targeting-different-environments/using-environments-for-deployment)

## License

MIT License - See [LICENSE](LICENSE) for details.
