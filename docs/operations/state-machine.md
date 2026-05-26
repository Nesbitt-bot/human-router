# State Machine

## Request States

| State | Description |
|-------|-------------|
| queued | Request created, awaiting placement |
| waiting_for_responder | Request available for claiming |
| claimed | Responder has claimed the request |
| answering | Responder is working on answer |
| answered | Answer submitted, awaiting selection |
| delivered | Answer delivered to sender |
| cancelled | Sender cancelled the request |
| aborted | Request superseded by newer generation |
| expired | No responder claimed in time |
| failed | Error occurred |

## Assignment States

| State | Description |
|-------|-------------|
| active | Responder has claimed |
| released | Responder released back to pool |
| answered | Answer submitted |
| aborted | Request was superseded |
| expired | Claim expired |

## Answer States

| State | Description |
|-------|-------------|
| draft | Being written |
| submitted | Submitted by responder |
| selected | Chosen as the answer |
| stale | Superseded |
| rejected | Rejected by sender/admin |

## Allowed Transitions

```
queued → waiting_for_responder
waiting_for_responder → claimed
waiting_for_responder → cancelled
waiting_for_responder → expired
waiting_for_responder → aborted

claimed → answering
claimed → cancelled
claimed → expired
claimed → aborted

answering → answered
answering → cancelled
answering → expired
answering → aborted

answered → delivered

any → failed (on error)
```

## Disallowed Transitions

- `aborted` → `answered`
- `cancelled` → `answered`
- `expired` → `answered`
- `delivered` → `aborted`
- `delivered` → `cancelled`

## Race Condition Handling

When responder submits answer and sender aborts simultaneously:

1. Database transaction checks current state
2. If request is `aborted`, answer submission fails with 409
3. If request is `claimed`/`answering`, answer succeeds
4. If answer submitted first, abort is marked but answer remains
