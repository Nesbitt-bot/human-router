# Docs Index

This document describes the Human Response Platform architecture and design decisions.

## Overview

The Human Response Platform provides an OpenAI-compatible API that substitutes human responders for AI models. Key design decisions:

### Why Async, Not Streaming?

Human responses can take hours or days. The HTTP connection cannot be held open indefinitely. Instead:

1. Sender submits a request
2. Immediate placeholder response with request ID
3. Sender polls for updates
4. When a human responds, the final answer is returned

### Why Placeholders Are Stored Messages

Placeholder messages are persisted to the database as regular messages because:

1. They provide conversation continuity
2. They can be counted for token accounting
3. They survive server restarts
4. They can be displayed in the UI like any other message

### Why Generation-Based Abortion?

When a sender asks a follow-up question, older pending requests in the same conversation may no longer be relevant. Generation-based superseding:

1. Each conversation has an `active_generation` counter
2. New requests increment this counter
3. Older requests with lower generations are marked `aborted`
4. Responders see a warning if they try to answer an aborted request

### How Duplicate Answers Are Prevented

The MVP uses `claim_then_answer` mode:

1. Responder claims a request (exclusive lock via DB unique constraint)
2. Only one responder can claim at a time
3. Request status changes to `claimed`
4. Other responders cannot claim the same request

### How Token Accounting Works

For MVP, we use deterministic approximation:

```
estimated_tokens = ceil(char_count / 4)
```

Every message creates a `TokenLedger` row:

- Sender prompt → `input_prompt` category
- Placeholder → `placeholder_output` category
- Human answer → `human_answer_output` category

Dashboard shows estimated tokens by day, category, conversation, and request.

### How Public Pools Work

Pools control task distribution:

- `public` pools: any authenticated responder can claim
- `private` pools: only pool members can claim
- All pools require authenticated responders in MVP

### Canonical Agent Rules Integration

The project uses `docs/vendor/agent-rules/` as a git submodule pointing to the owner's canonical `AGENTS.md` repository. This ensures:

1. Consistent agent behavior across projects
2. Centralized rule updates
3. No duplication of agent instructions

Project-specific overrides (if needed) go in `docs/AGENTS.md`.

## State Machine

See [docs/operations/state-machine.md](operations/state-machine.md) for detailed state transitions.

### Request States

- `queued` → `waiting_for_responder`
- `waiting_for_responder` → `claimed` | `expired` | `cancelled` | `aborted`
- `claimed` → `answering` | `expired` | `cancelled` | `aborted`
- `answering` → `answered` | `expired` | `cancelled` | `aborted`
- `answered` → `delivered`

### Disallowed Transitions

- `aborted` → `answered`
- `cancelled` → `answered`
- `expired` → `answered`

## Technology Choices

- **Backend**: Python FastAPI (async-native, rapid development)
- **Database**: PostgreSQL with asyncpg (relational, ACID)
- **Queue**: Redis + Arq (simple, lightweight)
- **Frontend**: Next.js 14 + React + TypeScript (SSR, type safety)
- **Styling**: Tailwind CSS (rapid UI development)

## Local Development

See [docs/deployment/docker-compose.md](deployment/docker-compose.md)

## Deployment

See [docs/deployment/jenkins.md](deployment/jenkins.md)
