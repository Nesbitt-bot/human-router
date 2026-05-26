# Responder API

## GET /api/responder/feed

Get available requests for a pool.

```bash
GET /api/responder/feed?pool_id=1
```

Response:
```json
{
  "pool_id": 1,
  "available_requests": [
    {
      "id": 123,
      "generation": 1,
      "prompt_preview": "What is the capital of France?...",
      "created_at": "2026-05-26T20:00:00Z",
      "expires_at": "2026-05-27T20:00:00Z"
    }
  ]
}
```

## POST /api/responder/requests/{id}/claim

Claim a request.

```bash
POST /api/responder/requests/123/claim
```

Response:
```json
{
  "request_id": 123,
  "assignment_id": 456,
  "status": "active",
  "expires_at": "2026-05-26T20:10:00Z"
}
```

Error: 409 if already claimed.

## POST /api/responder/requests/{id}/release

Release a claimed request.

```bash
POST /api/responder/requests/123/release
```

## POST /api/responder/requests/{id}/answer

Submit an answer.

```bash
POST /api/responder/requests/123/answer
{
  "content_markdown": "The capital of France is **Paris**."
}
```

## GET /api/responder/claimed

Get your claimed requests.

## POST /api/responder/presence

Update your presence status.

```bash
POST /api/responder/presence
{
  "status": "online"
}
```
