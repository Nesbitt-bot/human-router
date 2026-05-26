# Docker Compose Local Development

## Services

| Service | Port | Purpose |
|---------|------|---------|
| postgres | 5432 | Primary database |
| redis | 6379 | Queue & cache |
| api | 8000 | FastAPI backend |
| worker | - | Arq background jobs |
| web | 3000 | Next.js frontend |

## Environment Variables

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Key variables:

```
POSTGRES_USER=hrp_user
POSTGRES_PASSWORD=hrp_dev_password
POSTGRES_DB=human_response_platform
DATABASE_URL=postgresql+asyncpg://hrp_user:hrp_dev_password@postgres:5432/human_response_platform

REDIS_URL=redis://redis:6379/0

API_HOST_PORT=8000
WEB_HOST_PORT=3000

JWT_SECRET=change_this_in_production
```

## Commands

Start all services:
```bash
docker compose up --build
```

Run migrations:
```bash
docker compose exec api alembic upgrade head
```

Run tests:
```bash
docker compose exec api pytest
```

View logs:
```bash
docker compose logs -f api
```

Stop all services:
```bash
docker compose down -v
```

## Notes

- Container-to-container traffic uses service names (e.g., `postgres`, `redis`)
- Do not use `localhost` for inter-service communication
- Host ports are configurable via `.env`
- Volumes are named (postgres_data, redis_data) - use `-v` to remove data
