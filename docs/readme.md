# Human Response Platform - Project Summary

## What It Does

This platform allows senders to submit questions and get responses from human responders asynchronously. It provides an OpenAI-compatible API so existing AI client code can be swapped to use human responses with minimal changes.

## Runtime Shape

1. **Sender** sends a request via `/v1/chat/completions`
2. **Platform** returns immediate placeholder with request ID
3. **Platform** stores request in `waiting_for_responder` state
4. **Responder** sees request in feed, claims it
5. **Platform** updates state to `claimed`
6. **Responder** submits answer
7. **Platform** marks request `answered`, stores answer
8. **Sender** polls for updates, gets final answer

## Storage Shape

- **PostgreSQL**: All persistent state (users, requests, answers, messages, tokens)
- **Redis**: Background job queue (placeholder updates, expiration)
- **Local Filesystem**: Object storage (MVP only, S3-compatible later)

## Local Dev Bootstrap

```bash
# 1. Clone and setup submodules
git clone <repo>
cd human-response-platform
git submodule update --init --recursive

# 2. Copy environment file
cp .env.example .env

# 3. Start services
docker compose up --build

# 4. Run migrations
cd apps/api
alembic upgrade head

# 5. Create test data
python scripts/seed.py
```

## Deployment Topology

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Sender    │────▶│   Load      │────▶│   API       │
│   (Web/CLI) │     │   Balancer  │     │   Server    │
└─────────────┘     └─────────────┘     └─────────────┘
                                              │
                                      ┌───────┴───────┐
                                      ▼               ▼
                                ┌─────────────┐ ┌─────────────┐
                                │ PostgreSQL  │ │   Redis     │
                                │  (Primary)  │ │  (Queue)    │
                                └─────────────┘ └─────────────┘
                                      │               │
                                      ▼               ▼
                                ┌─────────────┐ ┌─────────────┐
                                │  Responder  │ │  Worker     │
                                │    UI       │ │  (Arq)      │
                                └─────────────┘ └─────────────┘
```

For production:
- API and Responder UI behind HTTPS load balancer
- PostgreSQL with read replicas
- Redis Cluster for queue
- S3-compatible object storage
- Jenkins for CI/CD (see `docs/deployment/jenkins.md`)
