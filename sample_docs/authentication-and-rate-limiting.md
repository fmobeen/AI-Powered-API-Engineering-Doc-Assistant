# Atlas API — Authentication & Rate Limiting

This guide covers how clients authenticate with Atlas and how to handle request throttling.

## Authentication

All API endpoints require a short-lived access token except `GET /v1/health`. Send the token using the HTTP Bearer scheme:

```http
Authorization: Bearer <access_token>
```

Obtain a token from your identity provider. Tokens are signed JWTs and should be treated as secrets: do not place them in source control, URLs, or client-side logs. Access tokens expire after **15 minutes**. When a token expires, request a new one through the configured OAuth 2.0 authorization-code flow.

If a request has no token or an invalid token, the API responds with `401 Unauthorized`:

```json
{
  "code": "unauthorized",
  "message": "A valid bearer token is required."
}
```

The health endpoint is public and does not need an `Authorization` header.

### Service-to-service authentication

For automated workloads, use a dedicated service identity and the client-credentials flow approved for your environment. Store client secrets in a managed secret store, rotate them regularly, and request only the scopes required by the service.

## Rate limiting

Authenticated clients may make **120 requests per minute per user**. The limit is applied over a rolling 60-second window. Requests that exceed the limit receive `429 Too Many Requests`.

Responses include these headers:

| Header | Meaning |
| --- | --- |
| `RateLimit-Limit` | Maximum requests allowed in the current window (`120`) |
| `RateLimit-Remaining` | Requests left in the current window |
| `RateLimit-Reset` | UTC Unix timestamp when the window resets |
| `Retry-After` | Seconds to wait before retrying a throttled request |

When a request is throttled, wait for the `Retry-After` duration and retry with exponential backoff and jitter. Avoid retrying immediately in a tight loop.

## Error response format

Errors use a JSON object with a stable machine-readable `code` and a human-readable `message`:

```json
{
  "code": "rate_limit_exceeded",
  "message": "Request limit exceeded. Retry after the indicated delay."
}
```

Common HTTP status codes are `400` for invalid input, `401` for authentication failures, `403` for insufficient permissions, `404` for missing resources, `409` for conflicts, and `429` for rate limits.

### Retry guidance

Retry idempotent `GET` requests and requests returning `429`, `502`, `503`, or `504`. Respect `Retry-After` when present. Do not automatically retry non-idempotent operations such as `POST` unless the request uses an idempotency key.
