# Human Response Platform

An OpenAI-compatible, asynchronous human response system where senders submit requests and get immediate placeholder responses, with real human responders answering asynchronously.

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.11+ (for local dev)
- Node.js 18+ (for local dev)

### Local Development

1. Clone the repository
2. Copy `.env.example` to `.env` and adjust values
3. Start the stack:

```bash
docker compose up --build
```

4. Access the web UI at http://localhost:3000
5. API is available at http://localhost:8000
6. API docs at http://localhost:8000/docs

### API Usage

Send a request:

```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -d '{
    "model": "human-pool/general",
    "stream": false,
    "messages": [
      {"role": "user", "content": "Hello, I need help with something"}
    ],
    "metadata": {
      "pool": "public/general",
      "abort_previous_pending": true
    }
  }'
```

Response (immediate placeholder):

```json
{
  "id": "chatcmpl_human_123",
  "object": "chat.completion",
  "created": 1700000000,
  "model": "human-pool/general",
  "choices": [{
    "index": 0,
    "message": {
      "role": "assistant",
      "content": "Waiting for a human responder. Request ID: 123. Status: waiting_for_responder."
    },
    "finish_reason": "stop"
  }],
  "usage": {
    "prompt_tokens": 15,
    "completion_tokens": 18,
    "total_tokens": 33
  },
  "human_status": {
    "request_id": "123",
    "status": "waiting_for_responder",
    "poll_after_seconds": 30,
    "expires_at": "2026-05-27T20:00:00Z"
  }
}
```

Poll for updates:

```bash
curl http://localhost:8000/v1/human-requests/123/openai
```

## Documentation

- [Architecture](docs/index.md)
- [API Documentation](docs/api/openai-compat.md)
- [Responder API](docs/api/responder-api.md)
- [Admin API](docs/api/admin-api.md)
- [Deployment](docs/deployment/jenkins.md)
- [Operations](docs/operations/state-machine.md)

## License

MIT
