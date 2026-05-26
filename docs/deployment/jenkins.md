# Jenkins CI/CD

## Prerequisites

- Jenkins server (2.400+)
- Docker plugin installed
- Pipeline plugin installed
- Credentials configured for:
  - Docker registry
  - PostgreSQL (for integration tests)
  - Redis (for integration tests)

## Pipeline Stages

### 1. Checkout
```groovy
checkout scm
```

### 2. Submodule Update
```groovy
sh 'git submodule update --init --recursive'
```

### 3. Backend Lint
```groovy
sh 'cd apps/api && ruff check .'
```

### 4. Backend Tests
```groovy
sh 'cd apps/api && pytest --cov=app'
```

### 5. Frontend Install
```groovy
sh 'cd apps/web && npm ci'
```

### 6. Frontend Lint
```groovy
sh 'cd apps/web && npm run lint'
```

### 7. Frontend Typecheck
```groovy
sh 'cd apps/web && npm run typecheck'
```

### 8. Frontend Tests
```groovy
sh 'cd apps/web && npm test'
```

### 9. Build Docker Images
```groovy
sh 'docker compose build'
```

### 10. Integration Smoke Test
```groovy
sh 'docker compose up -d'
sh 'sleep 30'
sh 'curl -f http://localhost:8000/health'
sh 'docker compose down'
```

### 11. Archive Test Reports
```groovy
archiveArtifacts artifacts: '**/test-results/**/*.xml'
```

### 12. Deploy Placeholder
```groovy
echo "Deploy stage - add production deployment hooks here"
// TODO: Add kubectl / ECS / Cloud Run deployment
```

## Jenkinsfile Example

See `Jenkinsfile` in repo root for the full pipeline definition.

## Environment Variables

Configure in Jenkins credentials:

- `DOCKER_REGISTRY` - Docker registry URL
- `DOCKER_USERNAME` - Registry username
- `DOCKER_PASSWORD` - Registry password
- `DEPLOY_TARGET` - Production environment
