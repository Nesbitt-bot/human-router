# Admin API

## GET /api/admin/pools

List all pools.

## POST /api/admin/pools

Create a new pool.

```bash
POST /api/admin/pools
{
  "slug": "general",
  "name": "General Pool",
  "description": "General purpose requests",
  "visibility": "public"
}
```

## GET /api/admin/requests

List requests with optional status filter.

```bash
GET /api/admin/requests?status=waiting_for_responder
```

## GET /api/admin/users

List all users.

## GET /api/admin/token-usage

Get global token usage.
