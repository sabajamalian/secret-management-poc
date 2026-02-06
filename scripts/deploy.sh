#!/bin/bash
# Deployment Script
# This script is called by GitHub Actions with secrets passed as environment variables

set -euo pipefail

ENVIRONMENT=${1:-development}

echo "=========================================="
echo "Deploying to: $ENVIRONMENT"
echo "Timestamp: $(date -u +"%Y-%m-%dT%H:%M:%SZ")"
echo "=========================================="

# Validate required environment variables
validate_secrets() {
    local required_vars=("DATABASE_URL" "API_KEY" "SECRET_KEY")
    local missing=()
    
    for var in "${required_vars[@]}"; do
        if [[ -z "${!var:-}" ]]; then
            missing+=("$var")
        fi
    done
    
    if [[ ${#missing[@]} -gt 0 ]]; then
        echo "❌ Missing required secrets: ${missing[*]}"
        echo "   These should be configured in GitHub Secrets"
        exit 1
    fi
    
    echo "✅ All required secrets are present"
}

# Mask secrets in logs
mask_value() {
    local value="$1"
    local visible=${2:-4}
    local len=${#value}
    
    if [[ $len -le $visible ]]; then
        echo "***"
    else
        local masked_len=$((len - visible))
        printf '%*s' "$masked_len" | tr ' ' '*'
        echo "${value: -$visible}"
    fi
}

# Log environment (without exposing secrets)
log_environment() {
    echo ""
    echo "Environment Configuration:"
    echo "  ENVIRONMENT: ${ENVIRONMENT}"
    echo "  DATABASE_URL: $(mask_value "${DATABASE_URL:-not set}")"
    echo "  API_KEY: $(mask_value "${API_KEY:-not set}")"
    echo "  REDIS_URL: ${REDIS_URL:+configured}"
    echo "  SENTRY_DSN: ${SENTRY_DSN:+configured}"
    echo ""
}

# Deploy based on environment
deploy() {
    case $ENVIRONMENT in
        development)
            echo "📦 Deploying to development..."
            # Development deployment logic
            # docker-compose -f docker-compose.dev.yml up -d
            ;;
        staging)
            echo "📦 Deploying to staging..."
            # Staging deployment - e.g., ECS, Kubernetes
            # aws ecs update-service --cluster staging --service myapp --force-new-deployment
            ;;
        production)
            echo "📦 Deploying to production..."
            # Production deployment with extra safety checks
            # aws ecs update-service --cluster production --service myapp --force-new-deployment
            ;;
        *)
            echo "❌ Unknown environment: $ENVIRONMENT"
            exit 1
            ;;
    esac
}

# Health check
health_check() {
    local url="${APP_URL:-http://localhost:8000}"
    local max_attempts=30
    local attempt=1
    
    echo "🏥 Running health check against $url..."
    
    while [[ $attempt -le $max_attempts ]]; do
        if curl -sf "$url/health" > /dev/null 2>&1; then
            echo "✅ Health check passed!"
            return 0
        fi
        
        echo "   Attempt $attempt/$max_attempts - waiting..."
        sleep 10
        ((attempt++))
    done
    
    echo "❌ Health check failed after $max_attempts attempts"
    return 1
}

# Main execution
main() {
    echo "Starting deployment process..."
    
    validate_secrets
    log_environment
    deploy
    
    if [[ "${SKIP_HEALTH_CHECK:-false}" != "true" ]]; then
        health_check
    fi
    
    echo ""
    echo "=========================================="
    echo "✅ Deployment to $ENVIRONMENT complete!"
    echo "=========================================="
}

main
