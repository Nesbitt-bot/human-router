# Placeholder Behavior

## Schedule

Default placeholder schedule:

1. **Immediately**: "Waiting for a human responder. Request ID: X. Status: waiting_for_responder."
2. **After 5 minutes**: "Still waiting. No responder has claimed this yet."
3. **After claim**: "A responder has claimed this and is preparing a response."
4. **Every 1 hour while active**, up to max 24 placeholders

## Idempotency

Placeholder generation is idempotent:

- Worker checks `placeholder_count` in database
- Only creates new placeholder if count < max
- Uses generation and request state to determine message

## Token Counting

Each placeholder creates a `TokenLedger` entry:

```
category: placeholder_output
estimated_tokens = ceil(char_count / 4)
billable_tokens = estimated_tokens
```

## Sender UI Behavior

- Polls every 30 seconds by default
- Shows placeholder as assistant message
- Updates when answer arrives
- Shows status badges (waiting, claimed, answered)

## Configuration

Set in `.env`:

```
PLACEHOLDER_INITIAL_DELAY=0
PLACEHOLDER_WAITING_DELAY=300
PLACEHOLDER_CLAIMED_DELAY=60
PLACEHOLDER_INTERVAL=3600
PLACEHOLDER_MAX_COUNT=24
```
