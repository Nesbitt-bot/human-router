# OpenAI-Compatible API

## POST /v1/chat/completions

Submit a new request. Returns immediately with a placeholder.

### Request

```json
{
  "model": "human-pool/general",
  "stream": false,
  "messages": [
    {"role": "user", "content": "What is the capital of France?"}
  ],
  "metadata": {
    "pool": "public/general",
    "conversation_id": "optional-conversation-id",
    "max_wait_seconds": 0,
    "max_thinking_seconds": 86400,
    "abort_previous_pending": true
  }
}
```

### Response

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
    "prompt_tokens": 10,
    "completion_tokens": 18,
    "total_tokens": 28
  },
  "human_status": {
    "request_id": "123",
    "status": "waiting_for_responder",
    "poll_after_seconds": 30,
    "expires_at": "2026-05-27T20:00:00Z"
  }
}
```

### Errors

**stream=true**:

```json
{
  "error": {
    "message": "streaming is not supported in the human response API. Set stream=false and poll for updates.",
    "type": "invalid_request_error",
    "param": "stream",
    "code": "streaming_not_supported"
  }
}
```

## GET /v1/human-requests/{id}

Get detailed status of a request.

```json
{
  "request_id": "123",
  "conversation_id": 1,
  "sender_id": 2,
  "pool_id": 1,
  "generation": 1,
  "status": "waiting_for_responder",
  "prompt_text": "What is the capital of France?",
  "created_at": "2026-05-26T20:00:00Z",
  "expires_at": "2026-05-27T20:00:00Z",
  "latest_message": {
    "role": "assistant",
    "content": "Waiting for a human responder...",
    "type": "placeholder",
    "created_at": "2026-05-26T20:00:00Z"
  }
}
```

## GET /v1/human-requests/{id}/openai

Get OpenAI-shaped response (for polling).

### While Pending

Returns latest placeholder message.

### When Answered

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
      "content": "The capital of France is Paris."
    },
    "finish_reason": "stop"
  }],
  "usage": {
    "prompt_tokens": 10,
    "completion_tokens": 8,
    "total_tokens": 18
  }
}
```

## POST /v1/human-requests/{id}/cancel

Cancel a pending request.

```json
{
  "request_id": "123",
  "status": "cancelled",
  "cancelled_at": "2026-05-26T20:30:00Z"
}
```
